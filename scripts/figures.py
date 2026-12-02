"""Regenerate every figure from raw results (spec 15.1: every figure must be
regenerable by script). Plain black/grey style for print.

    python scripts/figures.py
"""
import json
import os
import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from frontier import config, frontier as fr, theory  # noqa: E402

RESULTS = Path(os.environ.get("FRONTIER_RESULTS", ROOT / "results"))
FIG = Path(os.environ.get("FRONTIER_FIGURES", ROOT / "figures"))
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
    "font.size": 10, "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.direction": "out", "ytick.direction": "out", "legend.frameon": False,
    "savefig.dpi": 220, "savefig.bbox": "tight", "figure.dpi": 110,
})
XL = r"$|\Delta \mathrm{PPV}|$  (predictive-parity gap)"
YL = r"$|\Delta \mathrm{FPR}| + |\Delta \mathrm{FNR}|$  (error-rate gap)"
NICE = {"logreg": "Logistic reg.", "gbm": "Gradient boosting", "rf": "Random forest", "mlp": "MLP",
        "reweigh": "Reweighing (pre)", "post_threshold_opt": "Threshold opt. (post)",
        "in_expgrad_eo": "Exp. gradient, EO (in)", "in_expgrad_dp": "Exp. gradient, DP (in)"}
MARK = {"logreg": "o", "gbm": "s", "rf": "^", "mlp": "D", "reweigh": "v"}
IMARK = {"post_threshold_opt": "P", "in_expgrad_eo": "X", "in_expgrad_dp": "*"}


def staircase(p):
    p = p[np.argsort(p[:, 0])]
    xs = np.repeat(p[:, 0], 2)[1:]
    ys = np.repeat(p[:, 1], 2)[:-1]
    return xs, ys


def dev_run(gd="race", seed=0):
    p = RESULTS / "runs" / f"dev_{config.DEV_STATE}_{gd}_s{seed}.pkl"
    if not p.exists():
        return None
    with open(p, "rb") as f:
        return pickle.load(f)


def fig_frontier(r, name, xmax=0.25):
    fig, ax = plt.subplots(figsize=(5.2, 3.9))
    c = r["pooled"]["cloud"]
    ax.scatter(c[:, 0], c[:, 1], s=1.5, c="0.78", lw=0, rasterized=True, label="Achievable rules (sample)")
    lo, hi = r["pooled"]["band"]
    xg = r["x_grid"]
    ok = np.isfinite(lo) & np.isfinite(hi)
    ax.fill_between(xg[ok], lo[ok], hi[ok], step="post", color="0.55", alpha=0.45, lw=0,
                    label="95% bootstrap band")
    xs, ys = staircase(r["pooled"]["pareto"])
    ax.plot(xs, ys, color="black", lw=1.4, label="Measured frontier")
    xs, ys = staircase(r["predicted"]["pareto"])
    ax.plot(xs, ys, color="black", lw=1.1, ls="--", label=r"Predicted from $(\Delta p$, AUC$)$")
    ax.set_xlim(0, xmax); ax.set_ylim(0, None)
    ax.set_xlabel(XL); ax.set_ylabel(YL)
    ax.legend(loc="upper right", fontsize=8.5)
    fig.savefig(FIG / name); plt.close(fig)


def fig_models(r, name, xmax=0.25):
    fig, ax = plt.subplots(figsize=(5.2, 3.9))
    lo, hi = r["pooled"]["band"]
    xg = r["x_grid"]; ok = np.isfinite(lo) & np.isfinite(hi)
    ax.fill_between(xg[ok], lo[ok], hi[ok], step="post", color="0.8", lw=0, label="Frontier, 95% band")
    xs, ys = staircase(r["pooled"]["pareto"])
    ax.plot(xs, ys, color="black", lw=1.0)
    for n in r["matched"]:
        op = r["models"][n]["op"]
        ax.scatter(op["x"], op["y"], marker=MARK.get(n, "o"), s=38, facecolor="white",
                   edgecolor="black", lw=1.0, zorder=5, label=NICE.get(n, n))
    for k, v in r.get("interventions", {}).items():
        ax.scatter(v["x"], v["y"], marker=IMARK.get(k, "x"), s=55, color="black", zorder=6,
                   label=NICE.get(k, k))
    ax.set_xlim(0, xmax); ax.set_ylim(0, None)
    ax.set_xlabel(XL); ax.set_ylabel(YL)
    ax.legend(loc="upper right", fontsize=7.8, ncol=1)
    fig.savefig(FIG / name); plt.close(fig)


def fig_atlas(df, gd, name):
    d = df[df.group_def == gd].sort_values("dp")
    if d.empty:
        return
    fig, ax = plt.subplots(figsize=(5.6, 3.9))
    t1, t2 = d.auc.quantile([1 / 3, 2 / 3])
    for lab, m, fc in [(f"AUC < {t1:.3f}", d.auc < t1, "white"),
                       (f"{t1:.3f}–{t2:.3f}", (d.auc >= t1) & (d.auc < t2), "0.6"),
                       (f"AUC ≥ {t2:.3f}", d.auc >= t2, "black")]:
        dd = d[m]
        ax.errorbar(dd.dp, dd.d_star, yerr=[dd.d_star - dd.d_lo, dd.d_hi - dd.d_star], fmt="o", ms=4.5,
                    mfc=fc, mec="black", ecolor="0.45", elinewidth=0.7, capsize=0, label=lab)
    for _, row in d.iterrows():
        ax.annotate(row.state, (row.dp, row.d_star), fontsize=5.5, xytext=(2.5, 2), textcoords="offset points")
    gx = np.linspace(0, d.dp.max() * 1.05, 40)
    pa = float(d.p_A.median()); w = 0.5
    for auc, ls in [(d.auc.median(), "-")]:
        gy = [fr.d_star(*theory.predicted_region(pa, max(pa - g, 0.01), auc, auc, w)[:2]) for g in gx]
        ax.plot(gx, gy, color="black", lw=0.9, ls=ls, label=f"Theory, AUC = {auc:.3f}")
    ax.set_xlabel(r"Base-rate gap $\Delta p$"); ax.set_ylabel(r"Frontier distance from origin $d^*$")
    ax.set_xlim(0, None); ax.set_ylim(0, None)
    ax.legend(fontsize=7.8, loc="upper left")
    fig.savefig(FIG / name); plt.close(fig)


def fig_pred_meas(df, name):
    if df.empty:
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw=dict(width_ratios=[1.15, 1]))
    m = max(df.d_hi.max(), df.pred.max()) * 1.05
    for gd, mk in zip(config.GROUP_DEFS, ["o", "s"]):
        d = df[df.group_def == gd]
        a1.errorbar(d.pred, d.d_star, yerr=[d.d_star - d.d_lo, d.d_hi - d.d_star], fmt=mk, ms=4,
                    mfc="white" if gd == "race" else "0.5", mec="black", ecolor="0.5", elinewidth=0.6,
                    label=f"{gd} ({int(d.covered.sum())}/{len(d)} covered)")
        a2.scatter(d.dp, d.d_star - d.pred, marker=mk, s=16, facecolor="white" if gd == "race" else "0.5",
                   edgecolor="black", lw=0.7)
    a1.plot([0, m], [0, m], color="black", lw=0.8)
    a1.set_xlim(0, m); a1.set_ylim(0, m)
    a1.set_xlabel(r"Predicted $d^*$ from $(\Delta p$, AUC$)$"); a1.set_ylabel(r"Measured $d^*$")
    a1.legend(fontsize=7.5, loc="upper left")
    a2.axhline(0, color="black", lw=0.8)
    a2.set_xlabel(r"$\Delta p$"); a2.set_ylabel("Measured − predicted")
    fig.tight_layout(); fig.savefig(FIG / name); plt.close(fig)


def fig_noise(name):
    p = RESULTS / "noise.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(5.0, 3.5))
    base = d[d.noise == 0].iloc[0]
    ax.axhspan(base.d_star - base.spread / 2, base.d_star + base.spread / 2, color="0.85", lw=0,
               label="Spread across AUC-matched models")
    ax.errorbar(d.noise * 100, d.d_star, yerr=[d.d_star - d.lo, d.hi - d.d_star], fmt="o-", color="black",
                mfc="white", ms=5, lw=1, capsize=2, label=r"Frontier $d^*$ (95% CI)")
    ax.set_xlabel("Group-B positives recorded as negative (%)")
    ax.set_ylabel(r"$d^*$")
    ax.set_ylim(0, None)
    ax.legend(fontsize=8, loc="upper left")
    fig.savefig(FIG / name); plt.close(fig)


def fig_compas(name):
    p = RESULTS / "compas_region.npz"; j = RESULTS / "compas_reproduction.json"
    if not p.exists():
        return
    z = np.load(p); info = json.loads(j.read_text())
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.2), gridspec_kw=dict(width_ratios=[1, 1.25]))
    labels = ["FPR\nBlack", "FPR\nWhite", "FNR\nBlack", "FNR\nWhite"]
    pub = [r["published"] * 100 for r in info["table"]]
    rep = [r["reproduced"] * 100 for r in info["table"]]
    xx = np.arange(4)
    a1.bar(xx - 0.18, pub, 0.36, color="white", edgecolor="black", label="ProPublica (2016)")
    a1.bar(xx + 0.18, rep, 0.36, color="0.45", edgecolor="black", label="This work")
    for i, v in enumerate(rep):
        a1.text(i + 0.18, v + 1, f"{v:.1f}", ha="center", fontsize=7)
    a1.set_xticks(xx); a1.set_xticklabels(labels, fontsize=8); a1.set_ylabel("%"); a1.set_ylim(0, 60)
    a1.legend(fontsize=7.5, loc="upper left")
    c = z["cloud"]
    a2.scatter(c[:, 0], c[:, 1], s=1, c="0.8", lw=0, rasterized=True)
    ok = np.isfinite(z["lo"]) & np.isfinite(z["hi"])
    a2.fill_between(z["grid"][ok], z["lo"][ok], z["hi"][ok], step="post", color="0.55", alpha=0.45, lw=0)
    xs, ys = staircase(z["pareto"]); a2.plot(xs, ys, color="black", lw=1.3, label="Frontier (randomised)")
    xs, ys = staircase(z["pareto_det"]); a2.plot(xs, ys, color="black", lw=0.9, ls=":", label="Deterministic only")
    pp = info["propublica_point"]
    a2.scatter(pp["x"], pp["y"], marker="*", s=90, color="black", zorder=5, label="COMPAS cut-off (≥ Medium)")
    a2.set_xlim(0, 0.25); a2.set_ylim(0, None)
    a2.set_xlabel(r"$|\Delta$PPV$|$"); a2.set_ylabel(r"$|\Delta$FPR$|+|\Delta$FNR$|$")
    a2.legend(fontsize=7, loc="upper right")
    fig.tight_layout(); fig.savefig(FIG / name); plt.close(fig)


def fig_convexity(name):
    p = RESULTS / "convexity.json"
    if not p.exists():
        return
    rows = json.loads(p.read_text())
    row = max(rows, key=lambda r: r["gap"])
    fA, tA = theory.binormal_ops(row["auc"], n=1500); fB, tB = theory.binormal_ops(row["auc"], n=1500)
    x, y, _, _ = fr.pair_region(fA, tA, fB, tB, row["p_A"], row["p_B"], 0.5)
    P = np.column_stack([x, y])[fr.pareto(x, y)]
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    xs, ys = staircase(P); ax.plot(xs, ys, color="black", lw=1.2, label="Frontier (exact binormal ROC)")
    a, b, m = map(np.array, (row["point_1"], row["point_2"], row["midpoint"]))
    ax.plot([a[0], b[0]], [a[1], b[1]], color="black", ls="--", lw=0.9, label="Chord between two attainable points")
    ax.scatter(*m, s=30, color="black", zorder=5)
    ax.annotate(f"midpoint {row['gap']:.3f} below frontier\n(not attainable)", m, xytext=(10, 18),
                textcoords="offset points", fontsize=7.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.set_xlim(0, max(b[0], a[0]) * 1.4); ax.set_ylim(0, None)
    ax.set_xlabel(XL); ax.set_ylabel(YL)
    ax.set_title(f"$p_A$={row['p_A']}, $p_B$={row['p_B']}, AUC={row['auc']}", fontsize=9)
    ax.legend(fontsize=7.5, loc="upper right")
    fig.savefig(FIG / name); plt.close(fig)


def fig_atlas_coverage(name):
    p = RESULTS / "atlas_coverage.csv"
    if not p.exists():
        return
    df = pd.read_csv(p)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True)
    for ax, gd in zip(axes, ["race", "sex"]):
        d = df[df.group_def == gd]
        if d.empty:
            continue
        ax.errorbar(d.dp, d.d_star, yerr=[d.d_star - d.d_lo, d.d_hi - d.d_star], fmt="o", ms=3.5, mfc="white",
                    mec="black", ecolor="0.5", elinewidth=0.6, label="Measured d* (95% CI)")
        ax.scatter(d.dp, d.pred, marker="x", s=14, color="black", lw=0.8, label="Predicted from (Δp, AUC)")
        ax.set_title(f"ACSPublicCoverage, {gd} ({len(d)} states)", fontsize=9)
        ax.set_xlabel(r"Base-rate gap $\Delta p$")
        ax.set_xlim(0, None)
    axes[0].set_ylabel(r"$d^*$"); axes[0].set_ylim(0, None)
    axes[0].legend(fontsize=7, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / name); plt.close(fig)


def main():
    r = dev_run("race", 0)
    if r:
        fig_frontier(r, "fig_frontier_dev_race.png")
        fig_models(r, "fig_models_vs_frontier_race.png")
    r = dev_run("sex", 0)
    if r:
        fig_frontier(r, "fig_frontier_dev_sex.png")
        fig_models(r, "fig_models_vs_frontier_sex.png")
    if (RESULTS / "atlas.csv").exists():
        df = pd.read_csv(RESULTS / "atlas.csv")
        fig_atlas(df, "race", "fig_atlas_race.png")
        fig_atlas(df, "sex", "fig_atlas_sex.png")
        fig_pred_meas(df, "fig_pred_vs_measured.png")
    fig_noise("fig_label_noise.png")
    fig_compas("fig_compas_reproduction.png")
    fig_convexity("fig_convexity.png")
    fig_atlas_coverage("fig_atlas_coverage.png")
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
