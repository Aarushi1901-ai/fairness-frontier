"""Group-conditional metrics. Nothing here is ever pooled across groups."""
import numpy as np
from sklearn.metrics import roc_auc_score


def ece(scores, y, n_bins=15):
    """Expected calibration error with equal-mass bins."""
    if len(y) == 0:
        return np.nan
    order = np.argsort(scores)
    bins = np.array_split(order, min(n_bins, len(y)))
    tot = 0.0
    for b in bins:
        if len(b):
            tot += len(b) * abs(scores[b].mean() - y[b].mean())
    return tot / len(y)


def brier(scores, y):
    return float(np.mean((scores - y) ** 2))


def group_summary(scores, y, g):
    """Per-group base rate, AUC, ECE, Brier, and the KMR moments."""
    out = {}
    for k, name in ((0, "A"), (1, "B")):
        m = g == k
        s, t = scores[m], y[m]
        out[name] = dict(
            n=int(m.sum()),
            p=float(t.mean()),
            auc=float(roc_auc_score(t, s)) if 0 < t.sum() < len(t) else np.nan,
            ece=float(ece(s, t)),
            brier=brier(s, t),
            mean_score=float(s.mean()),
            # KMR moments: mean score among negatives (x) and positives (y)
            x_neg=float(s[t == 0].mean()),
            y_pos=float(s[t == 1].mean()),
        )
    return out


def rates_from_decisions(dec, y, g):
    """Group confusion-matrix rates for (possibly soft / randomised) decisions in [0,1]."""
    out = {}
    for k, name in ((0, "A"), (1, "B")):
        m = g == k
        d, t = dec[m], y[m]
        tp = float((d * t).sum()); fp = float((d * (1 - t)).sum())
        pos = float(t.sum()); neg = float(len(t) - t.sum())
        if pos == 0 or neg == 0:
            out[name] = dict(p=np.nan, tpr=np.nan, fpr=np.nan, fnr=np.nan, ppv=np.nan,
                             acc=np.nan, sel=np.nan, n=int(m.sum()))
            continue
        tpr = tp / pos; fpr = fp / neg
        out[name] = dict(p=pos / len(t), tpr=tpr, fpr=fpr, fnr=1 - tpr,
                         ppv=tp / (tp + fp) if tp + fp > 0 else np.nan,
                         acc=float(((d * t) + (1 - d) * (1 - t)).mean()),
                         sel=float(d.mean()), n=int(m.sum()))
    return out


def disparity(r):
    """(|dPPV|, |dFPR| + |dFNR|) from rates_from_decisions output."""
    a, b = r["A"], r["B"]
    x = abs(a["ppv"] - b["ppv"])
    y = abs(a["fpr"] - b["fpr"]) + abs(a["fnr"] - b["fnr"])
    return x, y
