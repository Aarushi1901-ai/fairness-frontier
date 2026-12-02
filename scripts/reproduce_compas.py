"""Gate 2: reproduce ProPublica's published COMPAS disparity figures.

Published (Angwin et al., 2016, "How We Analyzed the COMPAS Recidivism
Algorithm"), score "Medium" or "High" treated as high risk, recidivism within
730 days of screening as the outcome, population built from cox-parsed.csv
exactly as in ProPublica's truth_tables.py (re-implemented in
data.load_compas_propublica):

    False positive rate  Black 44.9%   White 23.5%
    False negative rate  Black 28.0%   White 47.7%

COMPAS is used ONLY as a reproduction target. The outcome is re-arrest
within two years, a proxy for re-offending that is itself shaped by policing;
ProPublica's filters and the label definition carry well-documented
limitations (see report, Section 3.1). No individual record is printed.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from frontier import data, frontier as fr, metrics, theory  # noqa: E402

PUBLISHED = {"fpr_black": 0.449, "fpr_white": 0.235, "fnr_black": 0.280, "fnr_white": 0.477}
TOL = 0.005  # half a percentage point, stated before running


def main(n_boot=1000):
    df = data.load_compas_propublica()
    n_all = len(df)
    df = df[df.race.isin(["African-American", "Caucasian"])].reset_index(drop=True)
    y = df.recid2y.values.astype(int)
    g = (df.race.values == "African-American").astype(int)  # B = Black
    dec = df.high.values.astype(float)                       # Medium or High

    r = metrics.rates_from_decisions(dec, y, g)
    got = {"fpr_black": r["B"]["fpr"], "fpr_white": r["A"]["fpr"],
           "fnr_black": r["B"]["fnr"], "fnr_white": r["A"]["fnr"]}
    rows = []
    for k, v in PUBLISHED.items():
        rows.append(dict(metric=k, published=v, reproduced=round(got[k], 4),
                         abs_diff=round(abs(got[k] - v), 4), within_tol=abs(got[k] - v) <= TOL))

    # Chouldechova identity check on the real confusion matrices
    ident = {}
    for name in ("A", "B"):
        q = r[name]
        ident[name] = dict(p=q["p"], ppv=q["ppv"], fnr=q["fnr"], fpr=q["fpr"],
                           fpr_from_identity=theory.chouldechova_fpr(q["p"], q["ppv"], q["fnr"]))

    # Achievable region for the COMPAS decile score itself (10 thresholds + randomisation)
    s = df.decile_score.values / 10.0
    thrA = np.arange(1, 11) / 10.0
    x_, y_, acc_, acc_best = fr.region_from_scores(s, y, g, thrA, thrA)
    xd, yd, _, _ = fr.region_from_scores(s, y, g, thrA, thrA, randomised=False)
    bs = fr.bootstrap({"compas": s}, y, g, n_boot=n_boot, seed=0,
                      points={"propublica": (*metrics.disparity(r), (dec == y).mean(), None)})
    lo, hi = fr.band(bs["__pooled__"]["curve"])
    summ = metrics.group_summary(s, y, g)
    out = dict(
        n_all_races=int(n_all), n=int(len(y)), n_black=int(g.sum()), n_white=int((1 - g).sum()),
        base_rate_black=r["B"]["p"], base_rate_white=r["A"]["p"],
        ppv_black=r["B"]["ppv"], ppv_white=r["A"]["ppv"],
        auc_black=summ["B"]["auc"], auc_white=summ["A"]["auc"],
        table=rows, all_within_tol=all(row["within_tol"] for row in rows),
        identity=ident, kmr=theory.kmr_check(summ),
        propublica_point=dict(zip(("x", "y"), metrics.disparity(r))),
        d_star=fr.d_star(x_, y_), d_star_det=fr.d_star(xd, yd),
        d_star_ci=list(np.nanpercentile(bs["__pooled__"]["d_star"], [2.5, 97.5])),
        acc_best=acc_best,
    )
    res = Path(__file__).resolve().parents[1] / "results"
    res.mkdir(exist_ok=True)
    (res / "compas_reproduction.json").write_text(json.dumps(out, indent=2, default=float))
    np.savez(res / "compas_region.npz", cloud=np.column_stack([x_, y_]),
             pareto=np.column_stack([x_, y_])[fr.pareto(x_, y_)],
             pareto_det=np.column_stack([xd, yd])[fr.pareto(xd, yd)],
             grid=fr.x_grid(), lo=lo, hi=hi)
    for row in rows:
        print(f"{row['metric']:10s} published {row['published']:.3f}  reproduced "
              f"{row['reproduced']:.4f}  diff {row['abs_diff']:.4f}  ok={row['within_tol']}")
    print(f"n={out['n']}  PPV black {out['ppv_black']:.3f} white {out['ppv_white']:.3f}")
    lo, hi = out["d_star_ci"]
    print(f"frontier distance d* = {out['d_star']:.4f}  (95% CI {lo:.4f} to {hi:.4f})")
    k = out["kmr"]
    print(f"KMR bound: eps={k['eps']:.4f} eta={k['eta']:.4f} -> |dp| <= {k['bound']:.3f}; actual dp = {k['dp']:.3f} (holds={k['holds']})")
    print("All four published rates reproduced within 0.5 pp:", out["all_within_tol"])
    return out


if __name__ == "__main__":
    main()
