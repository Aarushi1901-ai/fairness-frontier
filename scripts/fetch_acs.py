"""Download ACSIncome (2018, 1-Year, person survey) for every state and save one
compact Parquet file.

Run this on a machine that can reach www2.census.gov:

    pip install folktables pandas pyarrow
    python scripts/fetch_acs.py            # all states  (~1.5 GB download, ~30 MB output)
    python scripts/fetch_acs.py CA TX NY   # just these states

Output: data/acs_income_2018.parquet with the ten ACSIncome features, the
binary label (PINCP > 50,000), the state code, and the two protected
attributes (RAC1P, SEX). Raw Census files are deleted after each state so the
disk does not fill up.

Only public, released PUMS microdata is used. Nothing is linked to any other
source and no attempt is made to identify any person (ethics condition 10).
"""
import shutil
import sys
from pathlib import Path

import pandas as pd
from folktables import ACSDataSource, ACSIncome

STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS",
    "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY",
]

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_census"
OUT = ROOT / "data" / "acs_income_2018.parquet"


def main(states):
    frames = []
    for st in states:
        print(f"[{st}] downloading ...", flush=True)
        src = ACSDataSource(survey_year="2018", horizon="1-Year",
                            survey="person", root_dir=str(RAW))
        raw = src.get_data(states=[st], download=True)
        X, y, _ = ACSIncome.df_to_pandas(raw)
        df = X.copy()
        df["label"] = y.iloc[:, 0].astype("int8")
        df["ST"] = st
        for c in df.columns:
            if c not in ("ST",):
                df[c] = pd.to_numeric(df[c], downcast="integer")
        frames.append(df)
        print(f"[{st}] rows={len(df):,}", flush=True)
        shutil.rmtree(RAW, ignore_errors=True)

    out = pd.concat(frames, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT, index=False)
    print(f"saved {len(out):,} rows -> {OUT}  ({OUT.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main(sys.argv[1:] or STATES)
