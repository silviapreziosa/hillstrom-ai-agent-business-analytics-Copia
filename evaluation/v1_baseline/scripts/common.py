"""Shared utilities for the ITT e-mail analysis.

All scripts import from here so that loading, integrity checks, estimators and
multiplicity corrections are defined in exactly one place.
"""
from __future__ import annotations

import hashlib
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROJECT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT / "data" / "raw" / "hillstorm_no_indices.csv"
PROCESSED_DIR = PROJECT / "data" / "processed"
RESULTS_DIR = PROJECT / "results"
FIG_DIR = PROJECT / "figures"
LOG_DIR = PROJECT / "logs"

SEED = 20261124
N_BOOT = 10_000
N_PERM = 10_000

CONTROL = "No E-Mail"
TREATMENTS = ["Mens E-Mail", "Womens E-Mail"]
ARM_ORDER = [CONTROL, "Mens E-Mail", "Womens E-Mail"]
ARM_CODE = {CONTROL: "N", "Mens E-Mail": "M", "Womens E-Mail": "W"}

ALPHA = 0.05
Z_975 = float(stats.norm.ppf(0.975))

OUTCOMES = ["visit", "conversion", "spend"]


def ensure_dirs() -> None:
    for d in (PROCESSED_DIR, RESULTS_DIR, FIG_DIR, LOG_DIR):
        d.mkdir(parents=True, exist_ok=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw() -> pd.DataFrame:
    """Read the raw CSV. Never writes to it."""
    return pd.read_csv(RAW_PATH)


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Add analysis-only derived columns. Raw columns are preserved untouched."""
    out = df.copy()
    out["arm"] = out["segment"].map(ARM_CODE)
    out["treat_m"] = (out["arm"] == "M").astype(int)
    out["treat_w"] = (out["arm"] == "W").astype(int)
    out["log1p_history"] = np.log1p(out["history"])
    out["spend_positive"] = (out["spend"] > 0).astype(int)
    # Ordered version of history_segment for readable tables (original kept as-is)
    order = {
        "1) $0 - $100": 1,
        "2) $100 - $200": 2,
        "3) $200 - $350": 3,
        "4) $350 - $500": 4,
        "5) $500 - $750": 5,
        "6) $750 - $1,000": 6,
        "7) $1,000 +": 7,
    }
    out["history_segment_order"] = out["history_segment"].map(order)
    out["recency_cat"] = out["recency"].astype("category")
    return out


def integrity_checks(df: pd.DataFrame) -> list[dict]:
    """Hard integrity assertions. Returns rows for results/01_data_quality.csv."""
    rows: list[dict] = []

    def add(check, value, expected, status, detail=""):
        rows.append(
            {
                "check": check,
                "value": value,
                "expected": expected,
                "status": status,
                "detail": detail,
            }
        )

    add("row_count", len(df), 12799, "PASS" if len(df) == 12799 else "FAIL")
    counts = df["segment"].value_counts()
    for arm in ARM_ORDER:
        n = int(counts.get(arm, 0))
        add(f"arm_count[{arm}]", n, ">0", "PASS" if n > 0 else "FAIL")
    add("arm_total", int(counts.sum()), len(df), "PASS" if counts.sum() == len(df) else "FAIL")
    add("missing_cells", int(df.isna().sum().sum()), 0,
        "PASS" if df.isna().sum().sum() == 0 else "FAIL")

    viol_conv_visit = int(((df["conversion"] == 1) & (df["visit"] == 0)).sum())
    add("conversion_implies_visit", viol_conv_visit, 0,
        "PASS" if viol_conv_visit == 0 else "FAIL")

    viol_spend = int(((df["spend"] > 0) & (df["conversion"] == 0)).sum())
    add("spend_positive_only_if_conversion", viol_spend, 0,
        "PASS" if viol_spend == 0 else "FAIL")

    viol_conv_spend = int(((df["conversion"] == 1) & (df["spend"] == 0)).sum())
    add("conversion_implies_positive_spend", viol_conv_spend, 0,
        "PASS" if viol_conv_spend == 0 else "FAIL")

    neg_spend = int((df["spend"] < 0).sum())
    add("negative_spend", neg_spend, 0, "PASS" if neg_spend == 0 else "FAIL")

    rec_ok = bool(df["recency"].between(1, 12).all())
    add("recency_range_1_12", rec_ok, True, "PASS" if rec_ok else "FAIL",
        f"min={df['recency'].min()}, max={df['recency'].max()}")

    bands = df.groupby("history_segment")["history"].agg(["min", "max"])
    lo = {
        "1) $0 - $100": 0.0,
        "2) $100 - $200": 100.0,
        "3) $200 - $350": 200.0,
        "4) $350 - $500": 350.0,
        "5) $500 - $750": 500.0,
        "6) $750 - $1,000": 750.0,
        "7) $1,000 +": 1000.0,
    }
    band_viol = 0
    for seg, row in bands.iterrows():
        if row["min"] + 1e-9 < lo[seg]:
            band_viol += 1
    add("history_within_band", band_viol, 0, "PASS" if band_viol == 0 else "FAIL")

    dup_rows = int(df.duplicated(keep=False).sum())
    add("duplicate_rows_participating", dup_rows, "informational", "INFO",
        "No customer id; duplicates retained in primary analysis")

    binary_ok = all(set(df[c].unique()) <= {0, 1} for c in ["visit", "conversion", "newbie", "mens", "womens"])
    add("binary_coding_0_1", binary_ok, True, "PASS" if binary_ok else "FAIL")

    return rows


def welch_diff(y: np.ndarray, treat: np.ndarray) -> dict:
    """Two-group mean difference with HC3/Welch standard error.

    For the OLS model y ~ 1 + treat, the HC3 variance of the treatment coefficient
    equals s1^2/n1 + s0^2/n0 with unbiased group variances. Inference uses the
    normal approximation; Welch t is returned separately as a cross-check.
    """
    y = np.asarray(y, dtype=float)
    treat = np.asarray(treat, dtype=int)
    y1, y0 = y[treat == 1], y[treat == 0]
    n1, n0 = len(y1), len(y0)
    if n1 < 2 or n0 < 2:
        raise ValueError("Need at least two observations per group")
    m1, m0 = float(y1.mean()), float(y0.mean())
    v1, v0 = float(y1.var(ddof=1)), float(y0.var(ddof=1))
    est = m1 - m0
    se = float(np.sqrt(v1 / n1 + v0 / n0))
    if se == 0:
        p = 0.0 if est != 0 else 1.0
        lo = hi = est
    else:
        p = float(2 * stats.norm.sf(abs(est / se)))
        lo, hi = est - Z_975 * se, est + Z_975 * se
    welch = stats.ttest_ind(y1, y0, equal_var=False)
    # Satterthwaite df for the Welch cross-check
    if se > 0 and (v1 / n1 + v0 / n0) > 0:
        df_w = (v1 / n1 + v0 / n0) ** 2 / (
            (v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1)
        )
    else:
        df_w = np.nan
    return {
        "n_treat": n1,
        "n_control": n0,
        "mean_treat": m1,
        "mean_control": m0,
        "sd_treat": float(np.sqrt(v1)),
        "sd_control": float(np.sqrt(v0)),
        "estimate": est,
        "se": se,
        "p_raw": p,
        "ci_lo": lo,
        "ci_hi": hi,
        "welch_t": float(welch.statistic),
        "welch_df": float(df_w),
        "p_welch": float(welch.pvalue),
    }


def arm_subset(df: pd.DataFrame, code: str) -> pd.DataFrame:
    """Rows from the control arm and the requested treatment arm only.

    ITT contrasts are M vs N and W vs N; pooling the other treatment arm into the
    control group would change the estimand and is therefore blocked here.
    """
    if code not in ("M", "W"):
        raise ValueError("code must be 'M' or 'W'")
    sub = df[df["arm"].isin(["N", code])]
    return sub


def group_diff(df: pd.DataFrame, y_col: str, code: str) -> dict:
    """Two-arm ITT difference on the correct subset (control vs one treatment arm)."""
    sub = arm_subset(df, code)
    return welch_diff(sub[y_col].to_numpy(float), (sub["arm"] == code).to_numpy(int))


def holm(pvals: np.ndarray) -> np.ndarray:
    """Holm-Bonferroni adjusted p-values (step-down), preserving input order."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * p[idx]
        running = max(running, val)
        adj[idx] = min(1.0, running)
    return adj


def bh(pvals: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg adjusted p-values, preserving input order."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
    running = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        val = p[idx] * m / (rank + 1)
        running = min(running, val)
        adj[idx] = min(1.0, running)
    return adj


def smoke_test() -> dict:
    """Small deterministic check that the estimators behave as expected."""
    rng = np.random.default_rng(SEED)
    y = rng.normal(0, 1, 500)
    d = np.repeat([0, 1], 250)
    res = welch_diff(y, d)
    # holm sanity
    h = holm(np.array([0.001, 0.02, 0.04, 0.5]))
    return {
        "estimate": res["estimate"],
        "se": res["se"],
        "holm_min_le_raw": bool(h.min() <= 0.001 + 1e-12),
        "holm_max": float(h.max()),
    }


def env_info() -> dict:
    import matplotlib
    import scipy
    import statsmodels

    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "statsmodels": statsmodels.__version__,
        "matplotlib": matplotlib.__version__,
        "seed": SEED,
        "n_boot": N_BOOT,
        "n_perm": N_PERM,
    }
