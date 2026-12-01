"""Stage 03: primary ITT estimates for the frozen six-test family."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from common import (
    StageLogger,
    dump_json,
    get_run_id,
    load_config,
    read_raw_pandas,
    utc_now,
    write_csv,
)
from estimators import binary_diff, holm_adjust, welch_diff


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    arm_col = cfg["arms"]["column"]
    control = cfg["arms"]["control"]
    alpha = cfg["family"]["alpha"]
    with StageLogger("03_primary", run_id) as log:
        log.log(f"=== Stage 03 primary | run {run_id} | {utc_now()} ===")
        df = read_raw_pandas()

        # Arm counts used downstream.
        arm_rows = []
        for arm in [control] + cfg["arms"]["treatments"]:
            g = df[df[arm_col] == arm]
            arm_rows.append(
                {
                    "arm": arm,
                    "n": int(len(g)),
                    "visit_count": int(g["visit"].sum()),
                    "conversion_count": int(g["conversion"].sum()),
                    "spend_sum": float(g["spend"].sum()),
                    "visit_rate": float(g["visit"].mean()),
                    "conversion_rate": float(g["conversion"].mean()),
                    "mean_spend": float(g["spend"].mean()),
                    "mean_spend_among_converters": float(
                        g.loc[g["conversion"] == 1, "spend"].mean()
                    ),
                }
            )
        arm_counts = pd.DataFrame(arm_rows)
        write_csv(arm_counts, "arm_counts.csv")

        rows = []
        for i, spec in enumerate(cfg["family"]["tests"], start=1):
            treatment = spec["treatment"]
            ctrl = spec["control"]
            outcome = spec["outcome"]
            meta = cfg["outcomes"][outcome]
            gt = df.loc[df[arm_col] == treatment, meta["column"]].to_numpy()
            gc = df.loc[df[arm_col] == ctrl, meta["column"]].to_numpy()
            if meta["type"] == "binary":
                res = binary_diff(int(gt.sum()), len(gt), int(gc.sum()), len(gc), alpha)
                row = {
                    "test_id": f"T{i:02d}",
                    "treatment": treatment,
                    "control": ctrl,
                    "outcome": outcome,
                    "outcome_type": "binary",
                    "unit": meta["unit"],
                    "n_treat": res["n_treat"],
                    "n_control": res["n_control"],
                    "count_treat": res["count_treat"],
                    "count_control": res["count_control"],
                    "mean_treat": res["p_treat"],
                    "mean_control": res["p_control"],
                    "diff_natural": res["diff_natural"],
                    "diff": 100.0 * res["diff_natural"],
                    "se": 100.0 * res["se_natural"],
                    "ci_lo": 100.0 * res["ci_lo_natural"],
                    "ci_hi": 100.0 * res["ci_hi_natural"],
                    "p_raw": res["p_value"],
                    "method": "two_proportion_z",
                    "ci_method": "newcombe",
                    "sensitivity_ci_lo": 100.0 * res["wald_lo_natural"],
                    "sensitivity_ci_hi": 100.0 * res["wald_hi_natural"],
                }
            elif meta["type"] == "continuous":
                res = welch_diff(gt, gc, alpha)
                row = {
                    "test_id": f"T{i:02d}",
                    "treatment": treatment,
                    "control": ctrl,
                    "outcome": outcome,
                    "outcome_type": "continuous",
                    "unit": meta["unit"],
                    "n_treat": res["n_treat"],
                    "n_control": res["n_control"],
                    "count_treat": np.nan,
                    "count_control": np.nan,
                    "mean_treat": res["mean_treat"],
                    "mean_control": res["mean_control"],
                    "diff_natural": res["diff_natural"],
                    "diff": res["diff_natural"],
                    "se": res["se_natural"],
                    "ci_lo": res["ci_lo_natural"],
                    "ci_hi": res["ci_hi_natural"],
                    "p_raw": res["p_value"],
                    "method": "welch_t",
                    "ci_method": "welch_t",
                    "sensitivity_ci_lo": np.nan,
                    "sensitivity_ci_hi": np.nan,
                }
            else:
                raise ValueError(f"Unknown outcome type: {meta['type']}")
            rows.append(row)

        est = pd.DataFrame(rows)
        est["p_holm"] = holm_adjust(est["p_raw"].to_numpy())
        write_csv(est, "estimates_primary.csv")

        log.log(est.to_string(index=False))
        summary = {
            "n_tests": int(len(est)),
            "alpha": alpha,
            "correction": "holm",
            "n_rows": int(len(df)),
            "arm_counts": arm_counts.set_index("arm")["n"].to_dict(),
            "timestamp_utc": utc_now(),
        }
        dump_json(summary, "estimates_primary_summary.json")
        log.log("PASS: primary estimates written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
