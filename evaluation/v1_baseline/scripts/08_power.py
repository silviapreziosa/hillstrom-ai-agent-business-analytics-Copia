"""08 — Minimum detectable effects at 80% power.

Planning quantities computed from control-arm moments and the realized arm sizes.
Two alpha levels are shown: the unadjusted 5% two-sided level and the Holm
family-wise level (0.05 / 6) for each individual contrast.

Outputs
-------
results/08_mde.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

POWER = 0.80


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    primary = pd.read_csv(U.RESULTS_DIR / "03_itt_main.csv")
    n_tests = len(primary)
    rows = []

    for code in ["M", "W"]:
        sub = U.arm_subset(df, code)
        n1 = int((sub["arm"] == code).sum())
        n0 = int((sub["arm"] == "N").sum())
        ctrl = sub[sub["arm"] == "N"]
        for outcome in U.OUTCOMES:
            p0 = float(ctrl[outcome].mean())
            sd0 = float(ctrl[outcome].std(ddof=1))
            if outcome in ("visit", "conversion"):
                se = float(np.sqrt(p0 * (1 - p0) / n1 + p0 * (1 - p0) / n0))
                unit = "pp"
                scale = 100.0
            else:
                se = float(np.sqrt(sd0 ** 2 / n1 + sd0 ** 2 / n0))
                unit = "USD"
                scale = 1.0

            for label, alpha in [
                ("unadjusted_5pct", U.ALPHA),
                ("holm_family_0.05_over_6", U.ALPHA / n_tests),
            ]:
                z_crit = float(stats.norm.ppf(1 - alpha / 2))
                z_pow = float(stats.norm.ppf(POWER))
                mde = (z_crit + z_pow) * se
                prim = primary[(primary["contrast"] == f"{code} vs N") & (primary["outcome"] == outcome)].iloc[0]
                rows.append(
                    {
                        "contrast": f"{code} vs N",
                        "outcome": outcome,
                        "unit": unit,
                        "alpha_rule": label,
                        "alpha": alpha,
                        "z_critical": z_crit,
                        "power": POWER,
                        "n_treat": n1,
                        "n_control": n0,
                        "control_mean": p0,
                        "control_sd": sd0,
                        "mde": mde * scale,
                        "mde_relative_to_control_mean": (
                            float(mde / p0) if p0 > 0 else np.nan
                        ),
                        "observed_ci_halfwidth": float(
                            (prim["ci_hi_95"] - prim["ci_lo_95"]) / 2
                        ),
                        "note": "two-sided; control-arm moments; equal-variance approximation",
                    }
                )

    out = pd.DataFrame(rows)
    out.to_csv(U.RESULTS_DIR / "08_mde.csv", index=False)
    print(f"[08] wrote results/08_mde.csv rows={len(out)}")
    show = out[out["alpha_rule"] == "holm_family_0.05_over_6"][
        ["contrast", "outcome", "unit", "mde", "mde_relative_to_control_mean", "observed_ci_halfwidth"]
    ].copy()
    for c in ["mde", "mde_relative_to_control_mean", "observed_ci_halfwidth"]:
        show[c] = show[c].round(3)
    print("[08] MDE at Holm-adjusted alpha:\n", show.to_string(index=False))
    print("[08] DONE")


if __name__ == "__main__":
    main()
