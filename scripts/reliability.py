"""Reliability diagrams (spec 6.2: ECE and Brier must not stand alone).

Refits the AUC-matched zoo for the development state, seed 0 (same split and
matching as the dev runs), and plots group-conditional calibration curves
with 15 equal-mass bins for every model.

    python scripts/reliability.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from frontier import config, data, metrics, zoo  # noqa: E402
from frontier.data import make_split  # noqa: E402
import figures  # noqa: E402,F401  (shared matplotlib style)

NICE = {"logreg": "Logistic reg.", "gbm": "Gradient boosting", "rf": "Random forest", "mlp": "MLP", "reweigh": "Reweighing"}


def curve(s, y, bins=15):
    o = np.argsort(s)
    parts = np.array_split(o, bins)
    return np.array([s[p].mean() for p in parts]), np.array([y[p].mean() for p in parts])


def main():
    out = {}
    for gd in config.GROUP_DEFS:
        X, y, g, cat = data.load_acs(config.DEV_STATE, gd)
        sp = make_split(X, y, g, cat, seed=0, max_train=config.MAX_TRAIN, max_test=config.MAX_TEST)
        fitted, logs, target = zoo.match_zoo(sp, seed=0)
        _, labA, labB = config.GROUP_DEFS[gd][0], config.GROUP_DEFS[gd][3], config.GROUP_DEFS[gd][4]
        fig, axes = plt.subplots(1, 5, figsize=(11, 2.6), sharey=True)
        out[gd] = {}
        for ax, n in zip(axes, fitted):
            s = fitted[n].scores(sp.X_te)
            ax.plot([0, 1], [0, 1], color="0.6", lw=0.7)
            row = {}
            for k, lab, mk, fc in ((0, labA, "o", "white"), (1, labB, "s", "black")):
                m = sp.g_te == k
                px, py = curve(s[m], sp.y_te[m])
                ax.plot(px, py, marker=mk, ms=3, mfc=fc, mec="black", color="black", lw=0.8, label=lab)
                row[lab] = dict(ece=float(metrics.ece(s[m], sp.y_te[m])), brier=float(metrics.brier(s[m], sp.y_te[m])))
            out[gd][n] = row
            ax.set_title(NICE[n], fontsize=9)
            ax.set_xlim(0, 1); ax.set_ylim(0, 1)
            ax.set_xlabel("Mean predicted score", fontsize=8)
        axes[0].set_ylabel("Observed rate", fontsize=8)
        axes[0].legend(fontsize=7, loc="upper left")
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / f"fig_reliability_{gd}.png")
        plt.close(fig)
        print(gd, "done")
    (ROOT / "results" / "reliability.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
