"""06 — Secondary and exploratory analyses.

Contents
--------
1. M vs W descriptive contrast (not in the 6-test primary family).
2. Conditional quantities: conversion | visit and spend | conversion
   (post-treatment selection; descriptive only, not causal).
3. Two-part decomposition of the spend effect (descriptive mechanism).
4. Subgroup interaction tests (exploratory, BH-FDR 10% within the family).

Outputs
-------
results/06_secondary.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    rows = []

    def add(analysis, contrast, outcome, estimate, se, lo, hi, p, n, note, p_bh=np.nan):
        rows.append(
            {
                "analysis": analysis,
                "contrast": contrast,
                "outcome": outcome,
                "estimate": estimate,
                "se": se,
                "ci_lo": lo,
                "ci_hi": hi,
                "p_raw": p,
                "p_bh": p_bh,
                "n": n,
                "note": note,
            }
        )

    # --- 1. M vs W (secondary, not in primary family) --------------------------
    sub = df[df["arm"].isin(["M", "W"])].copy()
    sub["treat_m"] = (sub["arm"] == "M").astype(int)
    for outcome in U.OUTCOMES:
        d = U.welch_diff(sub[outcome].to_numpy(float), sub["treat_m"].to_numpy(int))
        scale = 100.0 if outcome in ("visit", "conversion") else 1.0
        add("M vs W (secondary)", "M vs W", outcome, d["estimate"] * scale, d["se"] * scale,
            d["ci_lo"] * scale, d["ci_hi"] * scale, d["p_raw"], len(sub),
            "unadjusted; exploratory, not multiplicity-controlled")

    # --- 2. Conditional quantities ---------------------------------------------
    visitors = df[df["visit"] == 1]
    converters = df[df["conversion"] == 1]
    for code in ["M", "W"]:
        s = visitors[visitors["arm"].isin(["N", code])]
        d = U.welch_diff(s["conversion"].to_numpy(float), (s["arm"] == code).to_numpy(int))
        add("conversion | visit (descriptive)", f"{code} vs N", "conversion|visit",
            d["estimate"] * 100, d["se"] * 100, d["ci_lo"] * 100, d["ci_hi"] * 100, d["p_raw"], len(s),
            "post-treatment selection; not an ITT effect")

        s = converters[converters["arm"].isin(["N", code])]
        d = U.welch_diff(s["spend"].to_numpy(float), (s["arm"] == code).to_numpy(int))
        add("spend | conversion (descriptive)", f"{code} vs N", "spend|conversion",
            d["estimate"], d["se"], d["ci_lo"], d["ci_hi"], d["p_raw"], len(s),
            "post-treatment selection; small n; not an ITT effect")

    # --- 3. Two-part decomposition ---------------------------------------------
    for code in ["M", "W"]:
        d_visit = U.group_diff(df, "visit", code)
        s = visitors[visitors["arm"].isin(["N", code])]
        d_cond = U.welch_diff(s["conversion"].to_numpy(float), (s["arm"] == code).to_numpy(int))
        s2 = converters[converters["arm"].isin(["N", code])]
        d_spend = U.welch_diff(s2["spend"].to_numpy(float), (s2["arm"] == code).to_numpy(int))
        # Descriptive decomposition of the unconditional spend difference
        add("two-part decomposition (descriptive)", f"{code} vs N", "visit_component",
            d_visit["estimate"] * 100, d_visit["se"] * 100, d_visit["ci_lo"] * 100,
            d_visit["ci_hi"] * 100, d_visit["p_raw"], len(df),
            "P(visit) difference, pp; component of total spend effect")
        add("two-part decomposition (descriptive)", f"{code} vs N", "conversion|visit_component",
            d_cond["estimate"] * 100, d_cond["se"] * 100, d_cond["ci_lo"] * 100,
            d_cond["ci_hi"] * 100, d_cond["p_raw"], len(s),
            "conversion | visit difference, pp; descriptive")
        add("two-part decomposition (descriptive)", f"{code} vs N", "spend|conversion_component",
            d_spend["estimate"], d_spend["se"], d_spend["ci_lo"], d_spend["ci_hi"],
            d_spend["p_raw"], len(s2),
            f"spend | conversion difference, USD; control P(visit)={df.loc[df['arm']=='N','visit'].mean():.4f}")

    # --- 4. Subgroup interaction tests (exploratory) ---------------------------
    df["arm_f"] = pd.Categorical(df["arm"], categories=["N", "M", "W"])
    tests = []
    for outcome in ["visit", "spend"]:
        for sg in ["newbie", "channel", "zip_code", "history_segment"]:
            formula = f"{outcome} ~ C(arm_f) * C({sg})"
            fit = smf.ols(formula, data=df).fit(cov_type="HC3")
            names = list(fit.params.index)
            terms = [t for t in names if ":" in t]
            R = np.zeros((len(terms), len(names)))
            for i, t in enumerate(terms):
                R[i, names.index(t)] = 1.0
            test = fit.wald_test(R, use_f=True, scalar=True)
            p = float(test.pvalue)
            tests.append(
                {
                    "analysis": "subgroup interaction (exploratory)",
                    "contrast": "joint interaction",
                    "outcome": outcome,
                    "estimate": np.nan,
                    "se": np.nan,
                    "ci_lo": np.nan,
                    "ci_hi": np.nan,
                    "p_raw": p,
                    "n": int(fit.nobs),
                    "note": f"arm x {sg}; Wald F test on {len(terms)} interaction terms, HC3",
                }
            )
    tdf = pd.DataFrame(tests)
    tdf["p_bh"] = U.bh(tdf["p_raw"].to_numpy())
    for r in tdf.itertuples():
        add(r.analysis, r.contrast, r.outcome, np.nan, np.nan, np.nan, np.nan, r.p_raw, r.n,
            r.note, p_bh=r.p_bh)

    out = pd.DataFrame(rows)
    out.to_csv(U.RESULTS_DIR / "06_secondary.csv", index=False)
    print(f"[06] wrote results/06_secondary.csv rows={len(out)}")

    show = out[["analysis", "contrast", "outcome", "estimate", "ci_lo", "ci_hi", "p_raw", "n"]].copy()
    for c in ["estimate", "ci_lo", "ci_hi"]:
        show[c] = show[c].round(3)
    show["p_raw"] = show["p_raw"].map(lambda v: "nan" if pd.isna(v) else f"{v:.4g}")
    print(show.to_string(index=False))
    print("[06] interaction p-values (BH within 8):")
    print(tdf[["outcome", "note", "p_raw", "p_bh"]].to_string(index=False))
    print("[06] DONE")


if __name__ == "__main__":
    main()
