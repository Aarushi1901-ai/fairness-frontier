"""Turn run files into the tables and statistics reported in the paper.

Outputs (results/):
  dev_summary.json      development state: model table, interventions, KMR, frontier stats
  atlas.csv             one row per (state, group definition)
  hypotheses.json       H1-H4 test results, exchange rate, coverage
  noise.csv             label-noise study
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from frontier import config  # noqa: E402

RESULTS = Path(os.environ.get("FRONTIER_RESULTS", ROOT / "results"))
RUNS = RESULTS / "runs"


def load(kind=None):
    out = []
    for p in sorted(RUNS.glob("*.pkl")):
        with open(p, "rb") as f:
            r = pickle.load(f)
        if kind is None or r.get("kind") == kind:
            out.append(r)
    return out


def ci(a):
    a = np.asarray(a, float)
    return [float(np.nanpercentile(a, 2.5)), float(np.nanpercentile(a, 97.5))]


# --------------------------------------------------------------------- dev state
def dev_summary(runs):
    out = {}
    for gd in config.GROUP_DEFS:
        rs = [r for r in runs if r["group_def"] == gd]
        if not rs:
            continue
        rs.sort(key=lambda r: r["seed"])
        r0 = rs[0]
        models = {}
        for n in r0["models"]:
            per = [r["models"][n] for r in rs if n in r["models"]]
            models[n] = dict(
                matched_all_seeds=all(m["matched"] for m in per),
                test_auc=float(np.mean([m["test_auc"] for m in per])),
                auc_A=float(np.mean([m["groups"]["A"]["auc"] for m in per])),
                auc_B=float(np.mean([m["groups"]["B"]["auc"] for m in per])),
                ece_A=float(np.mean([m["groups"]["A"]["ece"] for m in per])),
                ece_B=float(np.mean([m["groups"]["B"]["ece"] for m in per])),
                brier_A=float(np.mean([m["groups"]["A"]["brier"] for m in per])),
                brier_B=float(np.mean([m["groups"]["B"]["brier"] for m in per])),
                d_star=float(np.mean([m["d_star"] for m in per])),
                d_star_seed_sd=float(np.std([m["d_star"] for m in per])),
                d_star_ci=ci(np.concatenate([m["d_star_boot"] for m in per if "d_star_boot" in m]))
                if any("d_star_boot" in m for m in per) else [np.nan, np.nan],
                y_at_parity=float(np.mean([m["y_at_parity"] for m in per])),
                d_star_det=float(np.mean([m["d_star_det"] for m in per])),
                matched_seeds=int(sum(m["matched"] for m in per)),
                op_x=float(np.mean([m["op"]["x"] for m in per])),
                op_y=float(np.mean([m["op"]["y"] for m in per])),
                op_acc=float(np.mean([m["op"]["acc"] for m in per])),
                h1_inside_seeds=int(sum(bool(m.get("h1_inside")) for m in per)),
                h1_tested_seeds=int(sum(m.get("h1_inside") is not None for m in per)),
                h3_diff=[float(np.mean([m["h3_diff_vs_logreg"][i] for m in per if "h3_diff_vs_logreg" in m]))
                         for i in range(3)] if any("h3_diff_vs_logreg" in m for m in per) else None,
                h3_ci_excludes_zero_seeds=int(sum(
                    (m["h3_diff_vs_logreg"][1] > 0) or (m["h3_diff_vs_logreg"][2] < 0)
                    for m in per if "h3_diff_vs_logreg" in m)),
                kmr_tightness=float(np.mean([m["kmr"]["tightness"] for m in per])),
                kmr_bound=float(np.mean([m["kmr"]["bound"] for m in per])),
                kmr_eps=float(np.mean([m["kmr"]["eps"] for m in per])),
                kmr_eta=float(np.mean([m["kmr"]["eta"] for m in per])),
                kmr_holds_all=all(bool(m["kmr"]["holds"]) for m in per),
                knob=[m["knob"] for m in per], fits=[len(m["match_tries"]) for m in per],
            )
        ints = {}
        for k in r0.get("interventions", {}):
            per = [r["interventions"][k] for r in rs]
            ints[k] = dict(x=float(np.mean([v["x"] for v in per])), y=float(np.mean([v["y"] for v in per])),
                           acc=float(np.mean([v["acc"] for v in per])),
                           auc=float(np.mean([v["auc"] for v in per])) if "auc" in per[0] else None,
                           inside_seeds=int(sum(bool(v.get("inside")) for v in per)),
                           front_median=float(np.mean([v.get("front_median", np.nan) for v in per])),
                           gap_to_front=float(np.mean([v["y"] - v.get("front_median", np.nan) for v in per])))
        out[gd] = dict(
            seeds=[r["seed"] for r in rs], n_test=r0["n_test"], n_test_A=r0["n_test_A"],
            n_test_B=r0["n_test_B"], p_A=float(np.mean([r["p_A"] for r in rs])),
            p_B=float(np.mean([r["p_B"] for r in rs])), dp=float(np.mean([r["dp"] for r in rs])),
            target_auc=float(np.mean([r["target_auc"] for r in rs])),
            d_star=float(np.mean([r["pooled"]["d_star"] for r in rs])),
            d_star_ci=ci(np.concatenate([r["pooled"]["d_star_boot"] for r in rs])),
            y_at_parity=float(np.mean([r["pooled"]["y_at_parity"] for r in rs])),
            pred_d_star=float(np.mean([r["predicted"]["d_star"] for r in rs])),
            pred_y_at_parity=float(np.mean([r["predicted"]["y_at_parity"] for r in rs])),
            models=models, interventions=ints,
            minutes=float(sum(r["seconds"] for r in rs) / 60),
        )
    return out


# --------------------------------------------------------------------- atlas
def atlas(runs):
    rows = []
    key = lambda r: (r["state"], r["group_def"])
    groups = {}
    for r in runs:
        groups.setdefault(key(r), []).append(r)
    for (st, gd), rs in sorted(groups.items()):
        boots = np.concatenate([r["pooled"]["d_star_boot"] for r in rs if "d_star_boot" in r["pooled"]])
        auc = np.mean([np.mean([(r["models"][n]["groups"]["A"]["auc"] + r["models"][n]["groups"]["B"]["auc"]) / 2
                                for n in r["matched"]]) for r in rs])
        lo, hi = ci(boots)
        pred = float(np.mean([r["predicted"]["d_star"] for r in rs]))
        h1 = [bool(m.get("h1_inside")) for r in rs for n, m in r["models"].items() if n in r["matched"]]
        h3 = [((m["h3_diff_vs_logreg"][1] > 0) or (m["h3_diff_vs_logreg"][2] < 0))
              for r in rs for n, m in r["models"].items() if n in r["matched"] and n != "logreg"
              and "h3_diff_vs_logreg" in m]
        ints = [bool(v.get("inside")) for r in rs for v in r.get("interventions", {}).values()]
        kmr_t = [m["kmr"]["tightness"] for r in rs for n, m in r["models"].items() if n in r["matched"]]
        kmr_h = [bool(m["kmr"]["holds"]) for r in rs for n, m in r["models"].items() if n in r["matched"]]
        rows.append(dict(
            state=st, group_def=gd, seeds=len(rs), n_test_A=rs[0]["n_test_A"], n_test_B=rs[0]["n_test_B"],
            p_A=np.mean([r["p_A"] for r in rs]), p_B=np.mean([r["p_B"] for r in rs]),
            dp=np.mean([r["dp"] for r in rs]), auc=auc,
            auc_gap=np.mean([np.mean([abs(r["models"][n]["groups"]["A"]["auc"] - r["models"][n]["groups"]["B"]["auc"])
                                      for n in r["matched"]]) for r in rs]),
            d_star=np.mean([r["pooled"]["d_star"] for r in rs]), d_lo=lo, d_hi=hi,
            d_seed_sd=np.std([r["pooled"]["d_star"] for r in rs]),
            y_par=np.mean([r["pooled"]["y_at_parity"] for r in rs]),
            pred=pred, pred_y_par=np.mean([r["predicted"]["y_at_parity"] for r in rs]),
            covered=lo <= pred <= hi,
            n_matched=np.mean([len(r["matched"]) for r in rs]),
            h1_inside=int(sum(h1)), h1_n=len(h1), h3_sig=int(sum(h3)), h3_n=len(h3),
            int_inside=int(sum(ints)), int_n=len(ints),
            kmr_tight=float(np.nanmedian(kmr_t)), kmr_holds=all(kmr_h),
            small=rs[0]["n_test_B"] < 1000,
        ))
    return pd.DataFrame(rows)


def h2_tests(df):
    import statsmodels.formula.api as smf
    out = {}
    for gd, d in df.groupby("group_def"):
        if len(d) < 6:
            continue
        m = smf.wls("d_star ~ dp * auc", data=d, weights=1 / np.maximum((d.d_hi - d.d_lo) / 3.92, 1e-3) ** 2).fit()
        m_plus = smf.wls("d_star ~ dp * auc + auc_gap + np.log(n_test_B) + p_A",
                         data=d, weights=1 / np.maximum((d.d_hi - d.d_lo) / 3.92, 1e-3) ** 2).fit()
        ftest = m_plus.compare_f_test(m)
        # exchange rate: d d*/d AUC at the median gap, per AUC point (0.01)
        b = m.params
        med_dp = float(d.dp.median())
        exch = (b["auc"] + b["dp:auc"] * med_dp) * 0.01
        exch_lo = (b["auc"] + b["dp:auc"] * d.dp.quantile(0.25)) * 0.01
        exch_hi = (b["auc"] + b["dp:auc"] * d.dp.quantile(0.75)) * 0.01
        # matched pairs: similar dp and AUC -> are the frontiers indistinguishable?
        pairs, differ = 0, 0
        rr = d.reset_index(drop=True)
        for i in range(len(rr)):
            for j in range(i + 1, len(rr)):
                if abs(rr.dp[i] - rr.dp[j]) < 0.01 and abs(rr.auc[i] - rr.auc[j]) < 0.005:
                    pairs += 1
                    if rr.d_hi[i] < rr.d_lo[j] or rr.d_hi[j] < rr.d_lo[i]:
                        differ += 1
        resid = d.d_star - d.pred
        out[gd] = dict(
            n_states=int(len(d)), r2=float(m.rsquared), params={k: float(v) for k, v in b.items()},
            pvalues={k: float(v) for k, v in m.pvalues.items()},
            omitted_F=float(ftest[0]), omitted_p=float(ftest[1]),
            exchange_per_auc_point=float(exch), exchange_iqr=[float(exch_lo), float(exch_hi)],
            matched_pairs=pairs, matched_pairs_differ=differ,
            pred_vs_meas_r=float(np.corrcoef(d.pred, d.d_star)[0, 1]),
            pred_mean_residual=float(resid.mean()), pred_mae=float(resid.abs().mean()),
            coverage=float(d.covered.mean()),
            h1_inside=int(d.h1_inside.sum()), h1_n=int(d.h1_n.sum()),
            h3_sig=int(d.h3_sig.sum()), h3_n=int(d.h3_n.sum()),
            int_inside=int(d.int_inside.sum()), int_n=int(d.int_n.sum()),
            kmr_holds_all=bool(d.kmr_holds.all()), kmr_tight_median=float(d.kmr_tight.median()),
            dp_range=[float(d.dp.min()), float(d.dp.max())], auc_range=[float(d.auc.min()), float(d.auc.max())],
        )
    return out


def noise(runs):
    rows = []
    for r in runs:
        rows.append(dict(seed=r["seed"], noise=r["noise"], dp=r["dp"], d_star=r["pooled"]["d_star"],
                         lo=ci(r["pooled"]["d_star_boot"])[0], hi=ci(r["pooled"]["d_star_boot"])[1],
                         spread=max(r["models"][n]["d_star"] for n in r["matched"]) -
                         min(r["models"][n]["d_star"] for n in r["matched"]),
                         boot=r["pooled"]["d_star_boot"]))
    if not rows:
        return None, None
    df = pd.DataFrame(rows)
    agg = df.groupby("noise").agg(d_star=("d_star", "mean"), dp=("dp", "mean"),
                                  lo=("lo", "mean"), hi=("hi", "mean"), spread=("spread", "mean")).reset_index()
    base = df[df.noise == 0]
    res = {}
    for r_ in sorted(df.noise.unique()):
        if r_ == 0:
            continue
        cur = df[df.noise == r_]
        diffs = []
        for s in cur.seed:
            a = cur[cur.seed == s].boot.iloc[0]; b0 = base[base.seed == s].boot.iloc[0]
            diffs.append(a - b0)
        diffs = np.concatenate(diffs)
        res[str(r_)] = dict(shift=float(cur.d_star.mean() - base.d_star.mean()), ci=ci(diffs),
                            modelling_spread=float(base.spread.mean()))
    return agg, res


def main():
    out = {}
    dev = load("dev")
    if dev:
        out["dev"] = dev_summary(dev)
        (RESULTS / "dev_summary.json").write_text(json.dumps(out["dev"], indent=2, default=float))
    sweep = load("sweep")
    dev_for_atlas = [r for r in dev if r["seed"] in config.SEEDS_SWEEP]
    if sweep or dev_for_atlas:
        df = atlas(sweep + dev_for_atlas)
        df.to_csv(RESULTS / "atlas.csv", index=False)
        out["h2"] = h2_tests(df)
    agg, res = noise(load("noise"))
    if agg is not None:
        agg.to_csv(RESULTS / "noise.csv", index=False)
        out["h4"] = res
    (RESULTS / "hypotheses.json").write_text(json.dumps({k: v for k, v in out.items() if k != "dev"},
                                                        indent=2, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "dev"}, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main()
