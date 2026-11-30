"""Unit tests on synthetic cases with known answers (spec week 6)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from frontier import frontier as fr, metrics, theory  # noqa: E402


def scores_for(n, p, sep, rng):
    y = (rng.random(n) < p).astype(int)
    s = 1 / (1 + np.exp(-(rng.normal(size=n) + sep * (2 * y - 1))))
    return s, y


def region(sA, yA, sB, yB, **kw):
    s = np.r_[sA, sB]; y = np.r_[yA, yB]; g = np.r_[np.zeros(len(sA), int), np.ones(len(sB), int)]
    return fr.region_from_scores(s, y, g, fr.threshold_grid(sA), fr.threshold_grid(sB), **kw)


def test_pareto_hand_case():
    x = np.array([0.1, 0.2, 0.05, 0.3, 0.2])
    y = np.array([0.5, 0.1, 0.9, 0.05, 0.3])
    idx = fr.pareto(x, y)
    assert set(idx.tolist()) == {2, 0, 1, 3}           # (0.2, 0.3) is dominated by (0.2, 0.1)


def test_curve_is_monotone_and_matches_pareto():
    rng = np.random.default_rng(0)
    x, y = rng.random(500), rng.random(500)
    c = fr.curve(x, y, np.linspace(0, 1, 101))
    finite = c[np.isfinite(c)]
    assert np.all(np.diff(finite) <= 1e-12)
    assert np.isclose(finite[-1], y.min())


def test_equal_populations_reach_origin():
    """Identical groups: the same threshold for both gives zero disparity."""
    rng = np.random.default_rng(1)
    sA, yA = scores_for(20000, 0.4, 1.0, rng)
    sB, yB = sA.copy(), yA.copy()
    x, y, _, _ = region(sA, yA, sB, yB)
    assert fr.d_star(x, y) < 1e-9


def test_perfect_prediction_reaches_origin_even_with_base_rate_gap():
    """KMR degenerate case 1: perfect separation."""
    rng = np.random.default_rng(2)
    yA = (rng.random(5000) < 0.5).astype(int); yB = (rng.random(5000) < 0.2).astype(int)
    sA = 0.1 + 0.8 * yA; sB = 0.1 + 0.8 * yB
    x, y, _, _ = region(sA, yA, sB, yB)
    assert fr.d_star(x, y) < 1e-9


def test_gap_and_imperfect_prediction_bounded_away_from_origin():
    """The impossibility: dp > 0 and AUC < 1 -> d* > 0."""
    rng = np.random.default_rng(3)
    sA, yA = scores_for(30000, 0.5, 0.8, rng)
    sB, yB = scores_for(30000, 0.25, 0.8, rng)
    x, y, _, _ = region(sA, yA, sB, yB)
    assert fr.d_star(x, y) > 0.05


def test_randomisation_never_hurts():
    rng = np.random.default_rng(4)
    sA, yA = scores_for(20000, 0.5, 0.7, rng)
    sB, yB = scores_for(20000, 0.3, 0.7, rng)
    xr, yr, _, _ = region(sA, yA, sB, yB, randomised=True)
    xd, yd, _, _ = region(sA, yA, sB, yB, randomised=False)
    assert fr.d_star(xr, yr) <= fr.d_star(xd, yd) + 1e-12


def test_upper_hull_dominates_roc():
    rng = np.random.default_rng(5)
    s, y = scores_for(5000, 0.4, 0.6, rng)
    f, t = fr.roc_at(s, y, fr.threshold_grid(s))
    h = fr.upper_hull(f, t)
    assert np.all(np.diff(h[:, 0]) > 0)
    assert np.all(np.interp(f, h[:, 0], h[:, 1]) >= t - 1e-12)


def test_chouldechova_identity_numeric():
    rng = np.random.default_rng(6)
    for _ in range(200):
        s, y = scores_for(2000, rng.uniform(0.1, 0.9), rng.uniform(0.2, 2), rng)
        dec = (s >= rng.uniform(0.3, 0.7)).astype(float)
        r = metrics.rates_from_decisions(dec, y, np.zeros_like(y))["A"]
        if 0 < r["ppv"] < 1:
            assert np.isclose(theory.chouldechova_fpr(r["p"], r["ppv"], r["fnr"]), r["fpr"])


def test_kmr_bound_holds_on_random_scores():
    rng = np.random.default_rng(7)
    for _ in range(100):
        sA, yA = scores_for(4000, rng.uniform(0.1, 0.9), rng.uniform(0.1, 2), rng)
        sB, yB = scores_for(4000, rng.uniform(0.1, 0.9), rng.uniform(0.1, 2), rng)
        s = np.r_[sA, sB]; y = np.r_[yA, yB]; g = np.r_[np.zeros(4000, int), np.ones(4000, int)]
        q = theory.kmr_check(metrics.group_summary(s, y, g))
        assert q["holds"]


def test_binormal_auc():
    from sklearn.metrics import auc as area
    for a in (0.6, 0.75, 0.9):
        f, t = theory.binormal_ops(a, n=4000)
        o = np.argsort(f)
        assert abs(area(f[o], t[o]) - a) < 2e-3


def test_predicted_frontier_shrinks_with_auc_and_grows_with_gap():
    d = lambda pA, pB, auc: fr.d_star(*theory.predicted_region(pA, pB, auc, auc, 0.5)[:2])
    assert d(0.5, 0.3, 0.70) > d(0.5, 0.3, 0.85) > d(0.5, 0.3, 0.97)
    assert d(0.5, 0.45, 0.8) < d(0.5, 0.35, 0.8) < d(0.5, 0.25, 0.8)
    assert d(0.4, 0.4, 0.8) < 1e-6


@pytest.mark.parametrize("seed", [0, 1])
def test_bootstrap_band_contains_point_estimate(seed):
    rng = np.random.default_rng(seed)
    sA, yA = scores_for(4000, 0.5, 0.8, rng)
    sB, yB = scores_for(4000, 0.3, 0.8, rng)
    s = np.r_[sA, sB]; y = np.r_[yA, yB]; g = np.r_[np.zeros(4000, int), np.ones(4000, int)]
    bs = fr.bootstrap({"m": s}, y, g, n_boot=100, seed=seed)
    x_, y_, _, _ = fr.region_from_scores(s, y, g, fr.threshold_grid(sA), fr.threshold_grid(sB))
    lo, hi = np.nanpercentile(bs["m"]["d_star"], [1, 99])
    assert lo <= fr.d_star(x_, y_) <= hi
