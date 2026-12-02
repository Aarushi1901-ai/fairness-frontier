"""AUC-matched model zoo.

Every model has a single capacity knob. The knob is searched on the VALIDATION
split until validation AUC is within config.AUC_TOL of a common target. The
target is the lowest of the models' maximum attainable AUCs (minus a small
margin), so every model can in principle reach it by giving up capacity. Test
data is never touched during matching.

Models
  logreg       logistic regression, L1 penalty                knob: C
  gbm          LightGBM gradient boosting                     knob: number of trees (leaves shrink below 15 trees)
  rf           random forest                                  knob: max leaf nodes
  mlp          two-layer perceptron                           knob: L2 penalty alpha
  reweigh      L1 logistic regression, Kamiran-Calders weights (pre-processing)  knob: C

The L1 penalty is used as the linear models' knob because L2 shrinkage barely
changes the ranking (and hence the AUC) of a logistic regression.

In-processing (exponentiated-gradient reductions, Agarwal et al. 2018) and
post-processing (threshold optimiser, Hardt et al. 2016) produce randomised
DECISIONS rather than risk scores, so they are not AUC-matched; they are
evaluated as operating points against the frontier of the matched zoo
(see pipeline.py).
"""
import time
import warnings
from dataclasses import dataclass, field

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import config

warnings.filterwarnings("ignore", category=ConvergenceWarning)
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)


def _pre(cat, num):
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=50,
                              sparse_output=True), cat),
        ("num", StandardScaler(), num),
    ])


def kc_weights(y, g):
    """Kamiran & Calders reweighing: w(g,y) = P(g) P(y) / P(g,y)."""
    w = np.empty(len(y))
    for k in (0, 1):
        for lab in (0, 1):
            m = (g == k) & (y == lab)
            if m.any():
                w[m] = (g == k).mean() * (y == lab).mean() / m.mean()
    return w


@dataclass
class Spec:
    name: str
    lo: float
    hi: float
    log: bool
    integer: bool
    increasing: bool          # True if larger knob -> more capacity
    family: str = "sklearn"

    def knob(self, u):
        """Map capacity u in [0,1] (0 = least capacity) to the knob value."""
        u = u if self.increasing else 1 - u
        v = np.exp(np.log(self.lo) + u * (np.log(self.hi) - np.log(self.lo))) if self.log \
            else self.lo + u * (self.hi - self.lo)
        return int(round(v)) if self.integer else float(v)


SPECS = {
    "logreg": Spec("logreg", 2e-4, 10.0, True, False, True),
    "gbm": Spec("gbm", 1, 600, True, True, True),
    "rf": Spec("rf", 2, 4000, True, True, True),
    "mlp": Spec("mlp", 1e-4, 300.0, True, False, False),
    "reweigh": Spec("reweigh", 2e-4, 10.0, True, False, True),
}


class Fitted:
    def __init__(self, name, est, knob, fine=None):
        self.name, self.est, self.knob, self.fine = name, est, knob, fine

    def scores(self, X):
        return self.est.predict_proba(X)[:, 1]


def fit_expgrad(split, constraint="eo", seed=0, C=1.0):
    """In-processing arm: exponentiated-gradient reductions. The base learner is
    the AUC-matched L1 logistic regression (same C), so the method has the same
    capacity as the zoo it is compared against."""
    from fairlearn.reductions import DemographicParity, EqualizedOdds, ExponentiatedGradient
    cat = list(split.categorical)
    num = [c for c in split.X_tr.columns if c not in cat]
    base = Pipeline([("pre", _pre(cat, num)),
                     ("clf", LogisticRegression(C=C, penalty="l1", solver="liblinear",
                                                max_iter=300))])
    cons = EqualizedOdds(difference_bound=0.02) if constraint == "eo" \
        else DemographicParity(difference_bound=0.02)
    est = ExponentiatedGradient(base, cons, max_iter=25, sample_weight_name="clf__sample_weight")
    n = len(split.y_tr)
    idx = np.arange(n)
    if n > config.EXPGRAD_MAX_TRAIN:
        idx = np.sort(np.random.default_rng(seed).choice(n, config.EXPGRAD_MAX_TRAIN, replace=False))
    est.fit(split.X_tr.iloc[idx], split.y_tr[idx], sensitive_features=split.g_tr[idx])
    return est


# Continuous second-stage knob for integer-knob models: fraction of features
# considered per tree / split. Used only when adjacent integer settings straddle
# the target band.
FINE = {"gbm": (0.1, 1.0), "rf": (0.1, 1.0)}


def fit_one(name, knob, split, seed, fine=None):
    cat = list(split.categorical)
    num = [c for c in split.X_tr.columns if c not in cat]
    X, y, g = split.X_tr, split.y_tr, split.g_tr
    if name in ("logreg", "reweigh"):
        est = Pipeline([("pre", _pre(cat, num)),
                        ("clf", LogisticRegression(C=knob, penalty="l1", solver="liblinear",
                                                   max_iter=300))])
        kw = {"clf__sample_weight": kc_weights(y, g)} if name == "reweigh" else {}
        est.fit(X, y, **kw)
    elif name == "mlp":
        est = Pipeline([("pre", _pre(cat, num)),
                        ("clf", MLPClassifier((64, 32), alpha=knob, max_iter=60,
                                              early_stopping=True, random_state=seed))])
        est.fit(X, y)
    elif name == "gbm":
        import lightgbm as lgb
        # at low capacity the trees themselves shrink (stumps at knob=1), so the
        # model can be brought down to the target even when one full tree is too strong
        est = lgb.LGBMClassifier(n_estimators=knob, num_leaves=int(min(15, max(2, knob))), learning_rate=0.05,
                                 subsample=0.8, subsample_freq=1, random_state=seed,
                                 colsample_bytree=1.0 if fine is None else fine,
                                 verbose=-1, n_jobs=2)
        est.fit(X, y)
    elif name == "rf":
        est = RandomForestClassifier(n_estimators=100, max_leaf_nodes=knob, n_jobs=2,
                                     max_features=0.5 if fine is None else fine,
                                     random_state=seed, min_samples_leaf=5)
        est.fit(X, y)
    else:
        raise KeyError(name)
    return Fitted(name, est, knob, fine)


@dataclass
class MatchLog:
    name: str
    target: float
    tries: list = field(default_factory=list)   # (knob, val_auc, seconds)
    matched: bool = False
    knob: float = None
    val_auc: float = None


def _val_auc(f, split):
    return roc_auc_score(split.y_va, f.scores(split.X_va))


def match_zoo(split, names=None, seed=0, tol=config.AUC_TOL, max_iter=9, verbose=False):
    """Fit every model at full capacity, set the common target, then bisect each
    model's capacity until its validation AUC is within tol of the target."""
    names = names or list(SPECS)
    full = {}
    for n in names:
        t0 = time.time()
        f = fit_one(n, SPECS[n].knob(1.0), split, seed)
        full[n] = (f, _val_auc(f, split), time.time() - t0)
        if verbose:
            print(f"  {n:11s} full-capacity val AUC {full[n][1]:.4f} ({full[n][2]:.1f}s)")
    target = min(v[1] for v in full.values()) - 0.002
    fitted, logs = {}, {}
    for n in names:
        spec = SPECS[n]
        log = MatchLog(n, target)
        f, auc, sec = full[n]
        log.tries.append((spec.knob(1.0), auc, sec))
        best = (abs(auc - target), f, auc)
        lo, hi = 0.0, 1.0
        if abs(auc - target) > tol:
            for _ in range(max_iter):
                u = (lo + hi) / 2
                t0 = time.time()
                f_u = fit_one(n, spec.knob(u), split, seed)
                a = _val_auc(f_u, split)
                log.tries.append((spec.knob(u), a, time.time() - t0))
                if abs(a - target) < best[0]:
                    best = (abs(a - target), f_u, a)
                if abs(a - target) <= tol:
                    break
                if a > target:
                    hi = u
                else:
                    lo = u
        # second stage: integer knob straddles the band -> tune the continuous knob
        if best[0] > tol and n in FINE:
            above = sorted([(k, a) for k, a, _ in log.tries if a > target + tol], key=lambda t: t[1])
            if above:
                k_int = above[0][0]
                flo, fhi = FINE[n]
                for _ in range(6):
                    fm = (flo + fhi) / 2
                    t0 = time.time()
                    f_u = fit_one(n, k_int, split, seed, fine=fm)
                    a = _val_auc(f_u, split)
                    log.tries.append((f"{k_int}|{fm:.3f}", a, time.time() - t0))
                    if abs(a - target) < best[0]:
                        best = (abs(a - target), f_u, a)
                    if abs(a - target) <= tol:
                        break
                    if a > target:
                        fhi = fm
                    else:
                        flo = fm
        _, f_best, a_best = best
        log.matched = abs(a_best - target) <= tol
        log.knob, log.val_auc = f_best.knob, a_best
        fitted[n], logs[n] = f_best, log
        if verbose:
            print(f"  {n:11s} matched={log.matched} knob={f_best.knob:.4g} val AUC {a_best:.4f}"
                  f" (target {target:.4f}, {len(log.tries)} fits)")
    return fitted, logs, target


def fit_adversarial(split, seed=0, epochs=15):
    """In-processing arm: adversarial debiasing (Zhang et al. 2018) via
    Fairlearn's AdversarialFairnessClassifier with a PyTorch backend. The
    predictor has the same shape as the zoo's MLP (64-32); the adversary tries
    to recover the group from the prediction and the label (equalised odds)."""
    import torch
    from fairlearn.adversarial import AdversarialFairnessClassifier
    torch.manual_seed(seed)
    cat = list(split.categorical)
    num = [c for c in split.X_tr.columns if c not in cat]
    pre = _pre(cat, num).fit(split.X_tr)
    tr = lambda X: np.asarray(pre.transform(X).todense(), dtype=np.float32)
    est = AdversarialFairnessClassifier(
        backend="torch", predictor_model=[64, "leaky_relu", 32, "leaky_relu"],
        adversary_model=[8, "leaky_relu"], constraints="equalized_odds",
        batch_size=512, epochs=epochs, learning_rate=1e-3, alpha=1.0,
        random_state=seed, shuffle=True, progress_updates=None)
    est.fit(tr(split.X_tr), split.y_tr, sensitive_features=split.g_tr.astype(int))
    return est, tr
