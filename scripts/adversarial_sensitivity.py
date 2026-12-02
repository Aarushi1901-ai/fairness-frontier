"""One-seed sensitivity of the adversarial-debiasing arm to the adversary
weight alpha (deviation 3): CA, race, seed 0, alpha in {1.0, 0.3, 0.1}.

    python scripts/adversarial_sensitivity.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from frontier import config, data, metrics, zoo  # noqa: E402
from frontier.data import make_split  # noqa: E402


def main():
    import torch
    from fairlearn.adversarial import AdversarialFairnessClassifier
    X, y, g, cat = data.load_acs(config.DEV_STATE, "race")
    sp = make_split(X, y, g, cat, seed=0, max_train=config.MAX_TRAIN, max_test=config.MAX_TEST)
    num = [c for c in sp.X_tr.columns if c not in cat]
    pre = zoo._pre(cat, num).fit(sp.X_tr)
    tr = lambda Z: np.asarray(pre.transform(Z).todense(), dtype=np.float32)
    out = {}
    for alpha in (1.0, 0.3, 0.1):
        torch.manual_seed(0)
        est = AdversarialFairnessClassifier(
            backend="torch", predictor_model=[64, "leaky_relu", 32, "leaky_relu"], adversary_model=[8, "leaky_relu"],
            constraints="equalized_odds", batch_size=512, epochs=15, learning_rate=1e-3, alpha=alpha,
            random_state=0, shuffle=True, progress_updates=None)
        est.fit(tr(sp.X_tr), sp.y_tr, sensitive_features=sp.g_tr.astype(int))
        s = np.asarray(est._raw_predict(tr(sp.X_te))).ravel()
        r = metrics.rates_from_decisions((s >= 0.5).astype(float), sp.y_te, sp.g_te)
        x, yy = metrics.disparity(r)
        out[str(alpha)] = dict(x=x, y=yy, sel_A=r["A"]["sel"], sel_B=r["B"]["sel"])
        print(alpha, round(x, 3), round(yy, 3), round(r["A"]["sel"], 3), round(r["B"]["sel"], 3), flush=True)
    (ROOT / "results" / "adversarial_sensitivity.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
