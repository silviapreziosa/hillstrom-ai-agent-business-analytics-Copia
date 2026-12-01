"""01 — Load raw data, run integrity checks, save analysis dataset and derivation log.

Outputs
-------
results/01_data_quality.csv
data/processed/analysis.csv
data/processed/data_derivation_log.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U


def main() -> None:
    U.ensure_dirs()
    df = U.load_raw()
    print(f"[01] raw rows={len(df)}, columns={len(df.columns)}")
    print(f"[01] raw sha256={U.sha256(U.RAW_PATH)}")

    checks = U.integrity_checks(df)
    qc = pd.DataFrame(checks)
    qc.to_csv(U.RESULTS_DIR / "01_data_quality.csv", index=False)
    fails = qc[qc["status"] == "FAIL"]
    print(f"[01] integrity checks: {len(qc)} run, {len(fails)} failed")
    if len(fails):
        print(fails.to_string(index=False))
        raise SystemExit("Integrity checks failed; analysis halted.")

    # Row accounting: no rows are dropped in the primary analysis.
    n_start = len(df)
    n_drop = 0
    print(f"[01] rows retained: {n_start - n_drop} of {n_start} (dropped {n_drop}; reason: none)")

    # Duplicate diagnostics (retained; sensitivity run in 05)
    exact_dups = int(df.duplicated().sum())
    rows_in_dup_groups = int(df.duplicated(keep=False).sum())
    print(
        f"[01] exact duplicate rows={exact_dups}; rows in duplicate groups={rows_in_dup_groups}; "
        "retained because no customer id exists (see sensitivity 05)"
    )

    # Analysis dataset: raw columns unchanged + derived columns
    analysis = U.add_derived(df)
    assert len(analysis) == n_start
    analysis.to_csv(U.PROCESSED_DIR / "analysis.csv", index=False)
    print(f"[01] wrote data/processed/analysis.csv rows={len(analysis)}")

    derived = [
        ("arm", "maps segment to N/M/W codes; 0 rows changed, 0 rows added"),
        ("treat_m", "indicator arm == 'M'"),
        ("treat_w", "indicator arm == 'W'"),
        ("log1p_history", "log(1 + history), used only in sensitivity checks"),
        ("spend_positive", "indicator spend > 0; equals conversion (verified)"),
        ("history_segment_order", "ordered integer version of history_segment for tables"),
        ("recency_cat", "categorical recency (1..12) for adjusted models"),
    ]
    log = pd.DataFrame(
        {
            "derived_column": [d[0] for d in derived],
            "rule": [d[1] for d in derived],
            "input_rows": n_start,
            "output_rows": n_start,
            "rows_dropped": 0,
        }
    )
    log.to_csv(U.PROCESSED_DIR / "data_derivation_log.csv", index=False)
    print("[01] wrote data/processed/data_derivation_log.csv")

    # Pooled descriptive scale (not a treatment effect)
    desc = analysis[["visit", "conversion", "spend"]].describe().T
    desc["zero_share"] = [
        float((analysis["visit"] == 0).mean()),
        float((analysis["conversion"] == 0).mean()),
        float((analysis["spend"] == 0).mean()),
    ]
    desc.to_csv(U.RESULTS_DIR / "01_outcome_descriptives.csv")
    print("[01] pooled outcome descriptives:\n", desc[["mean", "std", "min", "max", "zero_share"]].round(4).to_string())

    # Spend model influence diagnostics (reported, nothing removed)
    import statsmodels.formula.api as smf

    fit = smf.ols("spend ~ C(arm)", data=analysis).fit()
    infl = fit.get_influence()
    cooks = infl.cooks_distance[0]
    leverage = infl.hat_matrix_diag
    diag = pd.DataFrame(
        {
            "metric": ["max_cooks_distance", "rows_cooks_gt_4_over_n", "max_leverage", "max_abs_standardized_resid"],
            "value": [
                float(np.max(cooks)),
                int((cooks > 4 / len(analysis)).sum()),
                float(np.max(leverage)),
                float(np.max(np.abs(infl.resid_studentized_internal))),
            ],
        }
    )
    diag.to_csv(U.RESULTS_DIR / "01_spend_influence.csv", index=False)
    print("[01] spend influence diagnostics:\n", diag.round(4).to_string(index=False))

    print("[01] DONE")


if __name__ == "__main__":
    main()
