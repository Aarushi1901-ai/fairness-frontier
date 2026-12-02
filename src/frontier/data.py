"""Data loading and splitting.

ACS:    data/acs_income_2018.parquet produced by scripts/fetch_acs.py
COMPAS: data/compas-scores-two-years.csv (ProPublica), reproduction target only
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

ACS_FEATURES = ["AGEP", "COW", "SCHL", "MAR", "OCCP", "POBP", "RELP", "WKHP", "SEX", "RAC1P"]
ACS_CATEGORICAL = ["COW", "SCHL", "MAR", "OCCP", "POBP", "RELP", "SEX", "RAC1P"]
# ACSPublicCoverage (folktables): public health coverage among low-income adults under 65
PUBCOV_FEATURES = ["AGEP", "SCHL", "MAR", "SEX", "DIS", "ESP", "CIT", "MIG", "MIL", "ANC",
                   "NATIVITY", "DEAR", "DEYE", "DREM", "PINCP", "ESR", "FER", "RAC1P"]
PUBCOV_CATEGORICAL = ["SCHL", "MAR", "SEX", "DIS", "ESP", "CIT", "MIG", "MIL", "ANC",
                      "NATIVITY", "DEAR", "DEYE", "DREM", "ESR", "FER", "RAC1P"]


@dataclass
class Split:
    X_tr: pd.DataFrame
    y_tr: np.ndarray
    g_tr: np.ndarray
    X_va: pd.DataFrame
    y_va: np.ndarray
    g_va: np.ndarray
    X_te: pd.DataFrame
    y_te: np.ndarray
    g_te: np.ndarray
    categorical: list


_ACS_CACHE = {}


TASK_FILES = {"income": "acs_income_2018.parquet", "coverage": "acs_pubcov_2018.parquet"}


def load_acs_all(path=None, task="income"):
    import os
    path = Path(path or (os.environ.get("FRONTIER_ACS") if task == "income" else None) or DATA / TASK_FILES[task])
    if path not in _ACS_CACHE:
        if not path.exists():
            raise FileNotFoundError(
                f"{path} not found. Run scripts/fetch_acs.py on a machine with "
                "access to www2.census.gov and copy the parquet into data/.")
        _ACS_CACHE[path] = pd.read_parquet(path)
    return _ACS_CACHE[path]


def acs_states(path=None, task="income"):
    return sorted(load_acs_all(path, task)["ST"].unique())


def load_acs(state, group_def="race", path=None, task="income"):
    """Return X, y, g (g = 0 for group A, 1 for group B), rows outside A/B dropped."""
    df = load_acs_all(path, task)
    df = df[df["ST"] == state]
    col, a, b, _, _ = config.GROUP_DEFS[group_def]
    df = df[df[col].isin([a, b])]
    g = (df[col].values == b).astype(np.int8)
    feats = ACS_FEATURES if task == "income" else PUBCOV_FEATURES
    cats = ACS_CATEGORICAL if task == "income" else PUBCOV_CATEGORICAL
    X = df[feats].reset_index(drop=True)
    y = df["label"].values.astype(np.int8)
    return X, y, g, cats


def load_compas(path=None):
    """ProPublica two-year recidivism file with ProPublica's own filters.

    Only aggregate quantities are ever reported. Names and other identifiers
    are dropped immediately on load (ethics condition 11).
    """
    path = Path(path or DATA / "compas-scores-two-years.csv")
    keep = ["age", "c_charge_degree", "race", "sex", "priors_count",
            "days_b_screening_arrest", "decile_score", "is_recid",
            "two_year_recid", "score_text", "juv_fel_count", "juv_misd_count",
            "juv_other_count"]
    df = pd.read_csv(path, usecols=lambda c: c in keep)
    df = df.loc[:, ~df.columns.duplicated()]
    # ProPublica filters (compas-analysis, Compas Analysis.ipynb)
    df = df[(df.days_b_screening_arrest <= 30) & (df.days_b_screening_arrest >= -30)]
    df = df[df.is_recid != -1]
    df = df[df.c_charge_degree != "O"]
    df = df[df.score_text != "N/A"]
    return df.reset_index(drop=True)


def load_compas_propublica(path=None):
    """Population used for ProPublica's published FPR/FNR table.

    Re-implements the logic of truth_tables.py in propublica/compas-analysis:
    rows of cox-parsed.csv are grouped by person; time at risk is the sum of
    (end - start); a recidivist re-offended within 730 days; a person is kept
    if they re-offended within 730 days or were observed for more than 730
    days, and had a valid COMPAS score. Identifiers are dropped on load.
    """
    path = Path(path or DATA / "cox-parsed.csv")
    cols = ["id", "race", "sex", "is_recid", "score_text", "decile_score", "start", "end"]
    df = pd.read_csv(path, usecols=lambda c: c in cols)
    df = df.loc[:, ~df.columns.duplicated()]
    df["span"] = df["end"] - df["start"]
    # consecutive rows with the same id form one person (as PeekyReader does)
    person = (df["id"] != df["id"].shift()).cumsum()
    first = df.groupby(person).first()
    first["lifetime"] = df.groupby(person)["span"].sum()
    recid = (first.is_recid == 1) & (first.lifetime <= 730)
    valid = ((first.is_recid != -1) & recid) | (first.lifetime > 730)
    score_ok = first.score_text.isin(["Low", "Medium", "High"])
    out = first[valid & score_ok].copy()
    out["recid2y"] = recid[valid & score_ok].astype(int)
    out["high"] = (out.score_text != "Low").astype(int)
    return out[["race", "sex", "decile_score", "score_text", "recid2y", "high"]].reset_index(drop=True)


def synthetic(n=20_000, p_a=0.45, p_b=0.30, sep=1.2, frac_b=0.4, seed=0):
    """Toy population with known base rates; used in tests and smoke runs."""
    rng = np.random.default_rng(seed)
    g = (rng.random(n) < frac_b).astype(np.int8)
    p = np.where(g == 1, p_b, p_a)
    y = (rng.random(n) < p).astype(np.int8)
    k = 6
    X = rng.normal(size=(n, k))
    X[:, :3] += sep * y[:, None] / np.sqrt(3)
    X[:, 3] += 0.5 * g
    cols = [f"x{i}" for i in range(k)]
    X = pd.DataFrame(X, columns=cols)
    X["grp"] = g
    return X, y, g, ["grp"]


def make_split(X, y, g, categorical, seed=0, max_train=None, max_test=None):
    """Stratified (group x label) train/val/test split. Fixed per seed."""
    rng = np.random.default_rng(seed)
    strata = g.astype(int) * 2 + y.astype(int)
    idx_tr, idx_va, idx_te = [], [], []
    f_tr, f_va, _ = config.SPLIT
    for s in np.unique(strata):
        ids = np.flatnonzero(strata == s)
        rng.shuffle(ids)
        n_tr = int(round(f_tr * len(ids)))
        n_va = int(round(f_va * len(ids)))
        idx_tr.append(ids[:n_tr])
        idx_va.append(ids[n_tr:n_tr + n_va])
        idx_te.append(ids[n_tr + n_va:])
    idx_tr, idx_va, idx_te = (np.concatenate(i) for i in (idx_tr, idx_va, idx_te))

    def cap(ids, m):
        if m is not None and len(ids) > m:
            ids = rng.choice(ids, size=m, replace=False)
        return np.sort(ids)

    idx_tr = cap(idx_tr, max_train)
    idx_va = cap(idx_va, max_train // 2 if max_train else None)
    idx_te = cap(idx_te, max_test)
    sel = lambda ids: (X.iloc[ids].reset_index(drop=True), y[ids], g[ids])
    return Split(*sel(idx_tr), *sel(idx_va), *sel(idx_te), categorical)
