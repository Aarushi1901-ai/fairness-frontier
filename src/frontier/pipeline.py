"""One (dataset, group definition, seed) run: split -> AUC-matched zoo ->
per-group measurement -> achievable region -> frontier with bootstrap band ->
theory prediction -> hypothesis checks."""
import time
import warnings

import numpy as np
from sklearn.metrics import roc_auc_score

from . import config, frontier as fr, metrics, theory, zoo
from .data import make_split


def operating_point(fitted, split):
    """Where the model actually sits when deployed as trained.

    Score models: single threshold 0.5. Reductions model: its own randomised
    classifier (soft decisions = probability of a positive decision).
    """
    s = fitted.scores(split.X_te)
    dec = (s >= 0.5).astype(float)
    r = metrics.rates_from_decisions(dec, split.y_te, split.g_te)
    x, y = metrics.disparity(r)
    acc = r["A"]["acc"] * r["A"]["n"] + r["B"]["acc"] * r["B"]["n"]
    return dict(x=x, y=y, acc=acc / (r["A"]["n"] + r["B"]["n"]), rates=r)


def _point(dec, split, **extra):
    r = metrics.rates_from_decisions(dec, split.y_te, split.g_te)
    x, y = metrics.disparity(r)
    acc = (r["A"]["acc"] * r["A"]["n"] + r["B"]["acc"] * r["B"]["n"]) / (r["A"]["n"] + r["B"]["n"])
    return dict(x=x, y=y, acc=acc, rates=r, **extra)


def expgrad_point(split, constraint="eo", seed=0, C=1.0):
    """In-processing: the reductions classifier's own randomised decisions on test."""
    est = zoo.fit_expgrad(split, constraint, seed, C=C)
    dec = est._pmf_predict(split.X_te)[:, 1]
    auc = float(roc_auc_score(split.y_te, dec))
    return _point(dec, split, auc=auc)


def adversarial_point(split, seed=0):
    """In-processing: adversarial debiasing, deployed at threshold 0.5."""
    est, tr = zoo.fit_adversarial(split, seed)
    s = np.asarray(est._raw_predict(tr(split.X_te))).ravel()  # soft score in [0, 1]
    return _point((s >= 0.5).astype(float), split, auc=float(roc_auc_score(split.y_te, s)))


def threshold_optimizer_point(fitted_lr, split, seed=0):
    """Post-processing (Hardt et al.) on top of the matched logistic regression,
    fitted on the validation split, evaluated on test."""
    from fairlearn.postprocessing import ThresholdOptimizer
    to = ThresholdOptimizer(estimator=fitted_lr.est, constraints="equalized_odds",
                            prefit=True, predict_method="predict_proba")
    to.fit(split.X_va, split.y_va, sensitive_features=split.g_va)
    dec = to._pmf_predict(split.X_te, sensitive_features=split.g_te)[:, 1]
    return _point(dec, split)


warnings.filterwarnings("ignore", category=RuntimeWarning)


def run(X, y, g, categorical, seed=0, n_boot=config.N_BOOT, models=None,
        max_train=config.MAX_TRAIN, max_test=config.MAX_TEST, verbose=False, tag="",
        interventions=True, adversarial=False):
    t0 = time.time()
    sp = make_split(X, y, g, categorical, seed=seed, max_train=max_train, max_test=max_test)
    fitted, logs, target = zoo.match_zoo(sp, names=models, seed=seed, verbose=verbose)
    scores = {n: f.scores(sp.X_te) for n, f in fitted.items()}
    yt, gt = sp.y_te, sp.g_te

    out = dict(tag=tag, seed=seed, target_auc=target, n_test=len(yt),
               n_test_A=int((gt == 0).sum()), n_test_B=int((gt == 1).sum()),
               p_A=float(yt[gt == 0].mean()), p_B=float(yt[gt == 1].mean()),
               models={}, x_grid=fr.x_grid())
    out["dp"] = abs(out["p_A"] - out["p_B"])

    # ---- point estimates per model
    regions = {}
    for n, s in scores.items():
        summ = metrics.group_summary(s, yt, gt)
        thrA, thrB = fr.threshold_grid(s[gt == 0]), fr.threshold_grid(s[gt == 1])
        x_, y_, acc_, acc_best = fr.region_from_scores(s, yt, gt, thrA, thrB)
        xd, yd, _, _ = fr.region_from_scores(s, yt, gt, thrA, thrB, randomised=False)
        regions[n] = (x_, y_)
        out["models"][n] = dict(
            matched=logs[n].matched, knob=logs[n].knob, val_auc=logs[n].val_auc,
            match_tries=logs[n].tries,
            test_auc=float(roc_auc_score(yt, s)), groups=summ,
            kmr=theory.kmr_check(summ), op=operating_point(fitted[n], sp),
            acc_best=acc_best, **fr.summarise(x_, y_),
            d_star_det=fr.d_star(xd, yd),
            pareto=np.column_stack([x_, y_])[fr.pareto(x_, y_)],
        )
    # ---- interventions evaluated as operating points (not AUC-matched; see zoo.py)
    out["interventions"] = {}
    if interventions:
        if "logreg" in fitted:
            out["interventions"]["post_threshold_opt"] = threshold_optimizer_point(fitted["logreg"], sp, seed)
        C = fitted["logreg"].knob if "logreg" in fitted else 1.0
        out["interventions"]["in_expgrad_eo"] = expgrad_point(sp, "eo", seed, C)
        out["interventions"]["in_expgrad_dp"] = expgrad_point(sp, "dp", seed, C)
        if adversarial:
            out["interventions"]["in_adversarial"] = adversarial_point(sp, seed)

    matched = [n for n in scores if out["models"][n]["matched"]]
    out["matched"] = matched
    px = np.concatenate([regions[n][0] for n in matched])
    py = np.concatenate([regions[n][1] for n in matched])
    out["pooled"] = dict(**fr.summarise(px, py), pareto=np.column_stack([px, py])[fr.pareto(px, py)],
                         cloud=_thin(px, py))

    # ---- theory prediction from (p_A, p_B, AUC_A, AUC_B) only
    aucA = float(np.mean([out["models"][n]["groups"]["A"]["auc"] for n in matched]))
    aucB = float(np.mean([out["models"][n]["groups"]["B"]["auc"] for n in matched]))
    wA = float((gt == 0).mean())
    qx, qy, _, _ = theory.predicted_region(out["p_A"], out["p_B"], aucA, aucB, wA)
    out["predicted"] = dict(auc_A=aucA, auc_B=aucB, **fr.summarise(qx, qy),
                            pareto=np.column_stack([qx, qy])[fr.pareto(qx, qy)])

    # ---- paired bootstrap
    if n_boot:
        pts = {f"model:{n}": (out["models"][n]["op"]["x"], out["models"][n]["op"]["y"],
                              out["models"][n]["op"]["acc"], n) for n in matched}
        pts.update({f"int:{k}": (v["x"], v["y"], v["acc"], None)
                    for k, v in out["interventions"].items()})
        bs = fr.bootstrap({n: scores[n] for n in matched}, yt, gt, n_boot, seed=seed, points=pts)
        lo, hi = fr.band(bs["__pooled__"]["curve"])
        out["pooled"]["band"] = (lo, hi)
        out["pooled"]["d_star_ci"] = tuple(np.nanpercentile(bs["__pooled__"]["d_star"], [2.5, 97.5]))
        out["pooled"]["y_par_ci"] = tuple(np.nanpercentile(bs["__pooled__"]["y_par"], [2.5, 97.5]))

        # H1: a point counts as inside the frontier only if it beats the 2.5th
        # percentile of the frontier value at its own |dPPV| and accuracy.
        def inside(key, py):
            fv = bs["__points__"][key]
            lower = float(np.nanpercentile(fv, 2.5))
            return lower, bool(py < lower - 1e-9)

        for n in matched:
            m = out["models"][n]
            m["d_star_ci"] = tuple(np.nanpercentile(bs[n]["d_star"], [2.5, 97.5]))
            m["d_star_boot"] = bs[n]["d_star"]
            if np.isfinite(m["op"]["x"]):
                m["h1_front_lower"], m["h1_inside"] = inside(f"model:{n}", m["op"]["y"])
                m["op_gap"] = m["op"]["y"] - float(np.nanmedian(bs["__points__"][f"model:{n}"]))
            else:
                m["h1_front_lower"], m["h1_inside"] = np.nan, None
        for k, v in out["interventions"].items():
            v["front_lower"], v["inside"] = inside(f"int:{k}", v["y"])
            v["front_median"] = float(np.nanmedian(bs["__points__"][f"int:{k}"]))
        # H3: paired differences in d* against logistic regression
        if "logreg" in matched:
            ref = bs["logreg"]["d_star"]
            for n in matched:
                diff = bs[n]["d_star"] - ref
                lo_, hi_ = np.nanpercentile(diff, [2.5, 97.5])
                out["models"][n]["h3_diff_vs_logreg"] = (float(np.nanmean(diff)), float(lo_), float(hi_))
        out["pooled"]["d_star_boot"] = bs["__pooled__"]["d_star"]
    out["seconds"] = time.time() - t0
    return out


def _thin(x, y, k=4000, seed=0):
    """A random subset of the achievable cloud, for plotting only."""
    if len(x) <= k:
        return np.column_stack([x, y])
    i = np.random.default_rng(seed).choice(len(x), k, replace=False)
    return np.column_stack([x[i], y[i]])
