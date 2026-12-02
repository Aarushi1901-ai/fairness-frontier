"""Experiment driver. Every run is written to results/runs/ and logged in
results/run_registry.csv (Annexure G). Excluded or flagged runs are listed,
never deleted.

    python scripts/run.py dev                     # development state, 5 seeds, 1000 bootstrap
    python scripts/run.py sweep --jobs 4          # every state, both group definitions
    python scripts/run.py sweep --states CA TX    # a subset
    python scripts/run.py noise                   # label-noise study (H4) on the dev state
    python scripts/run.py profile                 # time one full run, then extrapolate
"""
import argparse
import csv
import pickle
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from frontier import config, data, pipeline  # noqa: E402

import os
RESULTS = Path(os.environ.get("FRONTIER_RESULTS", ROOT / "results"))
RUNS = RESULTS / "runs"
REGISTRY = RESULTS / "run_registry.csv"
FIELDS = ["utc", "kind", "state", "group_def", "seed", "noise", "status", "reason",
          "n_test_A", "n_test_B", "target_auc", "n_matched", "seconds", "file"]


def log(row):
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    new = not REGISTRY.exists()
    with open(REGISTRY, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})


def one(kind, state, group_def, seed, n_boot, noise=0.0, interventions=True, max_train=config.MAX_TRAIN,
        adversarial=False, task="income"):
    name = f"{kind}_{state}_{group_def}_s{seed}" + (f"_r{int(noise*100):02d}" if kind == "noise" else "")
    path = RUNS / f"{name}.pkl"
    if path.exists():
        return path
    base = dict(utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), kind=kind,
                state=state, group_def=group_def, seed=seed, noise=noise, file=path.name)
    try:
        X, y, g, cat = data.load_acs(state, group_def, task=task)
        y_clean = y.copy()
        if noise > 0:
            # group-asymmetric under-recording: a fraction of group-B positives recorded as 0
            rng = np.random.default_rng(1000 + seed)
            flip = (g == 1) & (y == 1) & (rng.random(len(y)) < noise)
            y = y.copy(); y[flip] = 0
        nB_test = int(round(config.SPLIT[2] * (g == 1).sum()))
        if nB_test < config.MIN_GROUP_TEST:
            log({**base, "status": "excluded", "reason": f"group B test rows {nB_test} < {config.MIN_GROUP_TEST}"})
            return None
        out = pipeline.run(X, y, g, cat, seed=seed, n_boot=n_boot, tag=name,
                           interventions=interventions, max_train=max_train, adversarial=adversarial)
        out.update(state=state, group_def=group_def, kind=kind, noise=noise, task=task)
        if noise > 0:
            out["noise_flipped"] = int(((y_clean == 1) & (y == 0)).sum())
        RUNS.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(out, f)
        unmatched = [m for m, v in out["models"].items() if not v["matched"]]
        log({**base, "status": "ok", "reason": f"unmatched: {','.join(unmatched)}" if unmatched else "",
             "n_test_A": out["n_test_A"], "n_test_B": out["n_test_B"],
             "target_auc": round(out["target_auc"], 4), "n_matched": len(out["matched"]),
             "seconds": round(out["seconds"], 1)})
        print(f"{name}: dp={out['dp']:.3f} d*={out['pooled']['d_star']:.4f} "
              f"pred={out['predicted']['d_star']:.4f} ({out['seconds']:.0f}s)", flush=True)
        return path
    except Exception as e:  # logged, never silently dropped
        log({**base, "status": "failed", "reason": repr(e)[:300]})
        print(f"{name}: FAILED {e!r}", flush=True)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dev", "sweep", "noise", "profile", "adv", "cov"])
    ap.add_argument("--states", nargs="*")
    ap.add_argument("--groups", nargs="*", default=list(config.GROUP_DEFS))
    ap.add_argument("--seeds", nargs="*", type=int)
    ap.add_argument("--boot", type=int)
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args()

    if a.cmd == "profile":
        t = time.time()
        one("profile", config.DEV_STATE, "race", 0, config.N_BOOT_SWEEP)
        dt = time.time() - t
        n = len(data.acs_states()) * len(config.GROUP_DEFS) * len(config.SEEDS_SWEEP)
        print(f"one sweep run: {dt:.0f}s  -> full sweep {n} runs ~ {n*dt/3600:.1f} core-hours")
        return

    if a.cmd == "dev":
        for gd in a.groups:
            for s in a.seeds or config.SEEDS:
                one("dev", config.DEV_STATE, gd, s, a.boot or config.N_BOOT)
        return

    if a.cmd == "adv":
        # added after the main sweep (deviation 3): adversarial debiasing arm, development state
        for gd in a.groups:
            for s in a.seeds or config.SEEDS:
                one("adv", config.DEV_STATE, gd, s, a.boot or config.N_BOOT_SWEEP, adversarial=True)
        return

    if a.cmd == "cov":
        # added after the main sweep (deviation 4): second task, ACSPublicCoverage.
        # Development state with 3 seeds and all interventions; every other state with 1 seed.
        for gd in a.groups:
            for s in (0, 1, 2):
                one("covdev", config.DEV_STATE, gd, s, a.boot or config.N_BOOT_SWEEP, task="coverage")
        states = a.states or [st for st in data.acs_states(task="coverage") if st != config.DEV_STATE]
        for st in states:
            for gd in a.groups:
                one("cov", st, gd, 0, a.boot or config.N_BOOT_SWEEP, interventions=False, task="coverage")
        return

    if a.cmd == "noise":
        for r in config.NOISE_RATES:
            for s in a.seeds or config.SEEDS_SWEEP:
                one("noise", config.DEV_STATE, "race", s, a.boot or config.N_BOOT_SWEEP,
                    noise=r, interventions=False)
        return

    states = a.states or [s for s in data.acs_states() if s != config.DEV_STATE]
    jobs = [(st, gd, s) for st in states for gd in a.groups for s in (a.seeds or config.SEEDS_SWEEP)]
    nb = a.boot or config.N_BOOT_SWEEP
    if a.jobs > 1:
        from joblib import Parallel, delayed
        Parallel(n_jobs=a.jobs, verbose=5)(delayed(one)("sweep", st, gd, s, nb) for st, gd, s in jobs)
    else:
        for st, gd, s in jobs:
            one("sweep", st, gd, s, nb)


if __name__ == "__main__":
    main()
