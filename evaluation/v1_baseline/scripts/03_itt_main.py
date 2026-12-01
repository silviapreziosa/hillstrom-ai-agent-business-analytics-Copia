"""03 — Primary ITT estimates for the 6 pre-specified contrasts.

Estimator: two-group OLS (linear probability model for binary outcomes, level model
for spend) with HC3 robust standard errors, which for a two-group comparison equals
the Welch variance s1^2/n1 + s0^2/n0. Normal-approximation 95% CIs and two-sided p.

Multiplicity: Holm-Bonferroni across all 6 contrasts (FWER 5%).
Bonferroni simultaneous 95% CIs are reported alongside unadjusted CIs.

Each contrast uses ONLY the control arm and the relevant treatment arm
(M vs N and W vs N); the other treatment arm is never pooled into the control.

Outputs
-------
results/03_itt_main.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    print(f"[03] rows={len(df)}; arms={df['segment'].value_counts().to_dict()}")

    rows = []
    for arm_name, code in [("Mens E-Mail", "M"), ("Womens E-Mail", "W")]:
        sub = U.arm_subset(df, code)
        print(
            f"[03] contrast {code} vs N: n_treat={(sub['arm'] == code).sum()}, "
            f"n_control={(sub['arm'] == 'N').sum()}"
        )
        for outcome in U.OUTCOMES:
            d = U.group_diff(df, outcome, code)
            scale = 100.0 if outcome in ("visit", "conversion") else 1.0
            unit = "pp" if outcome in ("visit", "conversion") else "USD"
            rows.append(
                {
                    "contrast": f"{code} vs N",
                    "treatment_arm": arm_name,
                    "control_arm": U.CONTROL,
                    "outcome": outcome,
                    "unit": unit,
                    "n_treat": d["n_treat"],
                    "n_control": d["n_control"],
                    "mean_treat": d["mean_treat"],
                    "mean_control": d["mean_control"],
                    "estimate": d["estimate"] * scale,
                    "se": d["se"] * scale,
                    "ci_lo_95": d["ci_lo"] * scale,
                    "ci_hi_95": d["ci_hi"] * scale,
                    "p_raw": d["p_raw"],
                    "p_welch": d["p_welch"],
                    "welch_t": d["welch_t"],
                    "welch_df": d["welch_df"],
                    "sd_treat": d["sd_treat"],
                    "sd_control": d["sd_control"],
                }
            )

    res = pd.DataFrame(rows)
    res["p_holm"] = U.holm(res["p_raw"].to_numpy())
    z_sim = float(st.norm.ppf(1 - U.ALPHA / (2 * len(res))))
    res["ci_lo_sim"] = res["estimate"] - z_sim * res["se"]
    res["ci_hi_sim"] = res["estimate"] + z_sim * res["se"]
    res["multiplicity_note"] = (
        "p_holm = Holm-Bonferroni across 6 contrasts; ci_sim = Bonferroni simultaneous 95% "
        "family-wise CI; ci_95 unadjusted"
    )

    res.to_csv(U.RESULTS_DIR / "03_itt_main.csv", index=False)
    print(f"[03] wrote results/03_itt_main.csv rows={len(res)}")

    show = res[["contrast", "outcome", "estimate", "se", "ci_lo_95", "ci_hi_95", "p_raw", "p_holm"]].copy()
    for c in ["estimate", "se", "ci_lo_95", "ci_hi_95"]:
        show[c] = show[c].round(4)
    show["p_raw"] = show["p_raw"].map(lambda v: f"{v:.4g}")
    show["p_holm"] = show["p_holm"].map(lambda v: f"{v:.4g}")
    print("[03] primary ITT estimates:\n", show.to_string(index=False))
    print("[03] DONE")


if __name__ == "__main__":
    main()
