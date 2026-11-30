"""Convexity of the achievable set under randomised decision rules (spec Section 13).

Proposition (proved in Annexure B): for each group the set of attainable
(FPR, TPR) pairs under randomised rules is the region under the ROC convex
hull, which is convex; the joint set over two groups is a product of convex
sets and therefore convex. The error-rate gap y = |dFPR| + |dTPR| is a convex
function on it.

The disparity image is NOT convex in general, because PPV = p*TPR / (p*TPR +
(1-p)*FPR) is linear-fractional, not linear. This script finds an explicit
counterexample with exact (population-level) binormal ROC curves, so no
sampling noise is involved: two attainable disparity points whose midpoint is
strictly below the Pareto frontier, i.e. not attainable and not dominated by
any attainable point.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from frontier import frontier as fr, theory  # noqa: E402


MIN_DX = 0.03   # chord endpoints must be well separated, so the staircase
                # resolution of a sampled frontier cannot create a fake gap


def region(pA, pB, aucA, aucB, wA, n):
    fA, tA = theory.binormal_ops(aucA, n=n)
    fB, tB = theory.binormal_ops(aucB, n=n)
    return fr.pair_region(fA, tA, fB, tB, pA, pB, wA)


def find(pA, pB, aucA, aucB, wA=0.5):
    x, y, acc, _ = region(pA, pB, aucA, aucB, wA, 1500)
    P = np.column_stack([x, y])[fr.pareto(x, y)]
    best = None
    step = max(1, len(P) // 300)
    for i in range(0, len(P), step):
        for j in range(i + 1, len(P), step):
            if P[j, 0] - P[i, 0] < MIN_DX:
                continue
            m = (P[i] + P[j]) / 2
            front_at_m = fr.curve(x, y, np.array([m[0]]))[0]
            gap = front_at_m - m[1]          # > 0: midpoint lies strictly below the frontier
            if best is None or gap > best[0]:
                best = (gap, P[i], P[j], m, front_at_m)
    return best


def main():
    out = []
    for pA, pB, auc in [(0.45, 0.30, 0.80), (0.39, 0.51, 0.70), (0.50, 0.20, 0.85), (0.40, 0.33, 0.75)]:
        gap, a, b, m, fm = find(pA, pB, auc, auc)
        # confirm on a 4x denser grid: the frontier can only move down with more rules
        xd, yd, _, _ = region(pA, pB, auc, auc, 0.5, 6000)
        fm_dense = fr.curve(xd, yd, np.array([m[0]]))[0]
        gap = min(gap, fm_dense - m[1]); fm = min(fm, fm_dense)
        row = dict(p_A=pA, p_B=pB, auc=auc, point_1=a.tolist(), point_2=b.tolist(),
                   midpoint=m.tolist(), frontier_at_midpoint_x=float(fm), gap=float(gap),
                   non_convex=bool(gap > 1e-3))
        out.append(row)
        print(f"pA={pA} pB={pB} AUC={auc}:  P1=({a[0]:.4f},{a[1]:.4f})  P2=({b[0]:.4f},{b[1]:.4f})"
              f"  midpoint y={m[1]:.4f}  frontier y={fm:.4f}  gap={gap:.4f}  non-convex={gap > 1e-3}")
    res = Path(__file__).resolve().parents[1] / "results"
    res.mkdir(exist_ok=True)
    (res / "convexity.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
