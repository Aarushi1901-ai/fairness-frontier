"""Achievable region and Pareto frontier in disparity space.

A decision rule assigns each group its own operating point on that group's
ROC curve. Deterministic rules are single thresholds; randomised rules are
mixtures of two thresholds, which reach every point on the upper convex hull
of the group ROC curve. For every pair of group operating points we compute

    x = |PPV_A - PPV_B|                      (predictive parity / calibration gap)
    y = |FPR_A - FPR_B| + |FNR_A - FNR_B|    (error-rate balance gap)

subject to an accuracy floor (within ACC_SLACK of the best rule) and a minimum
selection rate per group, which rules out the trivial "reject everyone" rule.
The frontier is the lower-left Pareto boundary of the resulting point set.
"""
import numpy as np

from . import config


# ----------------------------------------------------------------- operating points
def threshold_grid(scores, n=config.N_THRESH):
    """Fixed thresholds for one group: score quantiles, computed once on the test split."""
    q = np.quantile(scores, np.linspace(0, 1, n))
    return np.unique(q)


def roc_at(scores, y, thr):
    """(FPR, TPR) for the rule 'positive iff score >= c' at each c in thr."""
    pos = np.sort(scores[y == 1]); neg = np.sort(scores[y == 0])
    tpr = (len(pos) - np.searchsorted(pos, thr, "left")) / max(len(pos), 1)
    fpr = (len(neg) - np.searchsorted(neg, thr, "left")) / max(len(neg), 1)
    return fpr, tpr


def upper_hull(f, t):
    """Upper concave hull of ROC points, including (0,0) and (1,1)."""
    pts = np.unique(np.column_stack([np.r_[0.0, f, 1.0], np.r_[0.0, t, 1.0]]), axis=0)
    pts = pts[np.lexsort((-pts[:, 1], pts[:, 0]))]
    _, first = np.unique(pts[:, 0], return_index=True)   # highest TPR at each FPR
    pts = pts[first]
    hull = []
    for p in pts:
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) >= 0:
                hull.pop()
            else:
                break
        hull.append(p)
    h = np.array(hull)
    # keep only the monotone upper part
    keep = np.r_[True, np.diff(h[:, 0]) > 0]
    return h[keep]


def group_ops(scores, y, thr, n_rand=config.N_RAND, randomised=True):
    """All operating points available to one group: deterministic + randomised."""
    f, t = roc_at(scores, y, thr)
    if not randomised:
        return f, t
    h = upper_hull(f, t)
    fr = np.linspace(0, 1, n_rand)
    tr = np.interp(fr, h[:, 0], h[:, 1])
    return np.r_[f, fr], np.r_[t, tr]


# ----------------------------------------------------------------- region
def pair_region(fA, tA, fB, tB, pA, pB, wA,
                slack=config.ACC_SLACK, min_sel=config.MIN_SELECTION):
    """Disparity coordinates (x, y) and accuracy for every admissible pair of operating points."""
    fA, tA = fA[:, None], tA[:, None]
    fB, tB = fB[None, :], tB[None, :]
    selA = pA * tA + (1 - pA) * fA
    selB = pB * tB + (1 - pB) * fB
    with np.errstate(divide="ignore", invalid="ignore"):
        ppvA = pA * tA / selA
        ppvB = pB * tB / selB
    accA = pA * tA + (1 - pA) * (1 - fA)
    accB = pB * tB + (1 - pB) * (1 - fB)
    acc = wA * accA + (1 - wA) * accB
    ok = (selA >= min_sel) & (selB >= min_sel)
    acc_best = acc[ok].max()
    if slack is not None:
        ok &= acc >= acc_best - slack
    x = np.abs(ppvA - ppvB)
    y = np.abs(fA - fB) + np.abs(tA - tB)          # |dFNR| == |dTPR|
    return x[ok], y[ok], acc[ok], acc_best


def region_from_scores(scores, y, g, thrA, thrB, randomised=True, **kw):
    mA, mB = g == 0, g == 1
    fA, tA = group_ops(scores[mA], y[mA], thrA, randomised=randomised)
    fB, tB = group_ops(scores[mB], y[mB], thrB, randomised=randomised)
    pA, pB = y[mA].mean(), y[mB].mean()
    wA = mA.mean()
    return pair_region(fA, tA, fB, tB, pA, pB, wA, **kw)


# ----------------------------------------------------------------- frontier
def pareto(x, y):
    """Indices of the lower-left Pareto set, ordered by increasing x."""
    order = np.lexsort((y, x))
    keep, best = [], np.inf
    for i in order:
        if y[i] < best:
            keep.append(i)
            best = y[i]
    return np.array(keep, dtype=int)


def x_grid():
    return np.linspace(0, config.X_GRID_MAX, config.X_GRID_N)


def curve(x, y, grid=None):
    """Frontier as a step function: smallest y attainable with |dPPV| <= grid value."""
    grid = x_grid() if grid is None else grid
    order = np.argsort(x, kind="stable")
    xs, cm = x[order], np.minimum.accumulate(y[order])
    idx = np.searchsorted(xs, grid, "right") - 1
    out = np.full(len(grid), np.inf)
    out[idx >= 0] = cm[idx[idx >= 0]]
    return out


def d_star(x, y):
    """Distance from the frontier to the origin (0 = all criteria jointly satisfiable)."""
    return float(np.sqrt(x ** 2 + y ** 2).min()) if len(x) else np.nan


def y_at_parity(x, y, tol=config.X_TOL):
    """Smallest error-rate gap attainable while |dPPV| <= tol."""
    m = x <= tol
    return float(y[m].min()) if m.any() else np.nan


def summarise(x, y):
    return dict(d_star=d_star(x, y), y_at_parity=y_at_parity(x, y), curve=curve(x, y))


# ----------------------------------------------------------------- bootstrap
def stratified_resample(y, g, rng):
    idx = []
    for k in (0, 1):
        for lab in (0, 1):
            ids = np.flatnonzero((g == k) & (y == lab))
            idx.append(rng.choice(ids, size=len(ids), replace=True))
    return np.concatenate(idx)


def front_at(x, y, acc, x0, acc0):
    """Frontier value at a given point: least error-rate gap among rules with
    |dPPV| <= x0 and accuracy >= acc0 (the point's own accuracy)."""
    m = (x <= x0) & (acc >= acc0)
    return float(y[m].min()) if m.any() else np.inf


def bootstrap(score_map, y, g, n_boot, seed=0, randomised=True, points=None):
    """Paired bootstrap over the test split.

    The same resample indices are used for every model, so per-model
    differences are paired. Thresholds are fixed from the full test split.
    Returns per-model and pooled (union over the zoo) frontier statistics.

    points: optional {name: (x, y, acc, excluded_model_or_None)}. For each, the
    frontier value at (x, acc) is recorded per resample, using every model
    except the excluded one (leave-one-out when a model is tested against the
    others).
    """
    points = points or {}
    rng = np.random.default_rng(seed)
    names = list(score_map)
    thr = {n: (threshold_grid(s[g == 0]), threshold_grid(s[g == 1])) for n, s in score_map.items()}
    G = config.X_GRID_N
    res = {n: dict(d_star=np.empty(n_boot), y_par=np.empty(n_boot), curve=np.empty((n_boot, G)))
           for n in names + ["__pooled__"]}
    res["__points__"] = {k: np.empty(n_boot) for k in points}
    for b in range(n_boot):
        idx = stratified_resample(y, g, rng)
        yb, gb = y[idx], g[idx]
        pooled_c = np.full(G, np.inf); pooled_d = np.inf; pooled_y = np.inf
        pv = {k: np.inf for k in points}
        for n in names:
            xa, ya, aa, best = region_from_scores(score_map[n][idx], yb, gb, *thr[n],
                                                  randomised=randomised, slack=None)
            keep = aa >= best - config.ACC_SLACK
            x_, y_ = xa[keep], ya[keep]
            for k, (px, py, pacc, excl) in points.items():
                if n != excl and np.isfinite(px):
                    pv[k] = min(pv[k], front_at(xa, ya, aa, px, pacc))
            c = curve(x_, y_)
            d = d_star(x_, y_); yp = y_at_parity(x_, y_)
            res[n]["curve"][b] = c; res[n]["d_star"][b] = d; res[n]["y_par"][b] = yp
            pooled_c = np.minimum(pooled_c, c); pooled_d = min(pooled_d, d)
            pooled_y = np.nanmin([pooled_y, yp])
        res["__pooled__"]["curve"][b] = pooled_c
        res["__pooled__"]["d_star"][b] = pooled_d
        res["__pooled__"]["y_par"][b] = pooled_y
        for k in points:
            res["__points__"][k][b] = pv[k]
    return res


def band(arr, lo=2.5, hi=97.5):
    return np.nanpercentile(arr, lo, axis=0), np.nanpercentile(arr, hi, axis=0)
