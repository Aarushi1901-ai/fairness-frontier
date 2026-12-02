"""Download a folktables ACS task (2018, 1-Year, person survey) for every state
and save one compact Parquet file.

Run this on a machine that can reach www2.census.gov:

    pip install folktables pandas pyarrow
    python scripts/fetch_acs.py                       # ACSIncome, all states
    python scripts/fetch_acs.py --task coverage       # ACSPublicCoverage, all states
    python scripts/fetch_acs.py CA TX NY              # just these states

Output: data/acs_income_2018.parquet or data/acs_pubcov_2018.parquet, holding
the task's features, the binary label, and the state code. Raw Census files are
deleted after each state so the disk does not fill up.

Only public, released PUMS microdata is used. Nothing is linked to any other
source and no attempt is made to identify any person (ethics condition 10).
"""
import argparse
import shutil
from pathlib import Path

import pandas as pd
from folktables import ACSDataSource, ACSIncome, ACSPublicCoverage

STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS",
    "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY",
]
TASKS = {"income": (ACSIncome, "acs_income_2018.parquet"),
         "coverage": (ACSPublicCoverage, "acs_pubcov_2018.parquet")}

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_census"


def main(states, task):
    problem, fname = TASKS[task]
    out_path = ROOT / "data" / fname
    frames = []
    for st in states:
        print(f"[{st}] downloading ...", flush=True)
        src = ACSDataSource(survey_year="2018", horizon="1-Year",
                            survey="person", root_dir=str(RAW))
        raw = src.get_data(states=[st], download=True)
        X, y, _ = problem.df_to_pandas(raw)
        df = X.copy()
        df["label"] = y.iloc[:, 0].astype("int8")
        df["ST"] = st
        for c in df.columns:
            if c != "ST":
                df[c] = pd.to_numeric(df[c], downcast="integer")
        frames.append(df)
        print(f"[{st}] rows={len(df):,}", flush=True)
        shutil.rmtree(RAW, ignore_errors=True)

    out = pd.concat(frames, ignore_index=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(out_path, index=False)
    print(f"saved {len(out):,} rows -> {out_path}  ({out_path.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("states", nargs="*")
    ap.add_argument("--task", choices=list(TASKS), default="income")
    a = ap.parse_args()
    main(a.states or STATES, a.task)
