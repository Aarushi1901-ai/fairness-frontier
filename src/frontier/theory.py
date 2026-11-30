"""Theory module. Deliberately shares no code path with the empirical
frontier construction except the final disparity bookkeeping in pair_region,
which is pure arithmetic on (FPR, TPR, p).

Contents
  chouldechova_fpr     exact identity FPR = p/(1-p) * (1-PPV)/PPV * (1-FNR)
  kmr_bound            approximate impossibility: dp <= (eta + 2 eps + 2 eta p_B)/(1 - s_A)
  predicted_region     achievable region predicted from (p_A, p_B, AUC_A, AUC_B) alone,
                       under an equal-variance binormal score model
"""
import numpy as np
from scipy.stats import norm

from . import config
from .frontier import pair_region


def chouldechova_fpr(p, ppv, fnr):
    return p / (1 - p) * (1 - ppv) / ppv * (1 - fnr)


# ------------------------------------------------------------------ KMR
def kmr_quantities(summary):
    """From metrics.group_summary output, the quantities used by the KMR bound.

    eps_g = |E[R | g] - p_g|            calibration-in-the-large error
    eta   = max(|x_A - x_B|, |y_A - y_B|) balance error (x: mean score of negatives,
                                         y: mean score of positives)
    s_g   = y_g - x_g                   score separation (1 means perfect prediction)
    """
    A, B = summary["A"], summary["B"]
    eps_A = abs(A["mean_score"] - A["p"]); eps_B = abs(B["mean_score"] - B["p"])
    eta = max(abs(A["x_neg"] - B["x_neg"]), abs(A["y_pos"] - B["y_pos"]))
    s_A = A["y_pos"] - A["x_neg"]; s_B = B["y_pos"] - B["x_neg"]
    return dict(eps=max(eps_A, eps_B), eta=eta, s_A=s_A, s_B=s_B,
                dp=abs(A["p"] - B["p"]), p_A=A["p"], p_B=B["p"])


def kmr_bound(eps, eta, s_ref, p_other):
    """Upper bound on |p_A - p_B| for an eps-calibrated, eta-balanced score.

    Derivation (Annexure B):  E[R|g] = p_g + e_g  gives  p_g = (x_g - e_g) / (1 - s_g).
    Subtracting the two groups and bounding term by term:
        |dp| <= (eta + 2 eps + 2 eta p_other) / (1 - s_ref).
    Taking either group as the reference gives a valid bound; we use the smaller.
    """
    return (eta + 2 * eps + 2 * eta * p_other) / (1 - s_ref)


def kmr_check(summary):
    q = kmr_quantities(summary)
    b1 = kmr_bound(q["eps"], q["eta"], q["s_A"], q["p_B"])
    b2 = kmr_bound(q["eps"], q["eta"], q["s_B"], q["p_A"])
    q["bound"] = min(b1, b2)
    q["tightness"] = q["dp"] / q["bound"] if q["bound"] > 0 else np.nan
    q["holds"] = q["dp"] <= q["bound"] + 1e-12
    return q


# ------------------------------------------------------------------ predicted frontier
def binormal_ops(auc, n=config.N_THRESH + config.N_RAND):
    """ROC of an equal-variance binormal score with the given AUC (concave, so
    randomisation adds nothing)."""
    mu = np.sqrt(2) * norm.ppf(np.clip(auc, 0.5 + 1e-6, 1 - 1e-9))
    c = np.linspace(-6, mu + 6, n)
    fpr = norm.sf(c)
    tpr = norm.sf(c - mu)
    return fpr, tpr


def predicted_region(p_A, p_B, auc_A, auc_B, w_A, **kw):
    fA, tA = binormal_ops(auc_A)
    fB, tB = binormal_ops(auc_B)
    return pair_region(fA, tA, fB, tB, p_A, p_B, w_A, **kw)
