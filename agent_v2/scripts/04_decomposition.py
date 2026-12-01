"""Stage 04: descriptive two-part spending decomposition, both orderings."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from common import (
    PROJECT_ROOT,
    StageLogger,
    dump_json,
    get_run_id,
    load_config,
    read_csv,
    utc_now,
    write_csv,
)

sys.path.insert(0, str(PROJECT_ROOT))
from checks.check_decomposition import (  # noqa: E402
    expected_parts,
    verify_decomposition_ordering,
)


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    with StageLogger("04_decomposition", run_id) as log:
        log.log(f"=== Stage 04 decomposition | run {run_id} | {utc_now()} ===")
        arms = read_csv("arm_counts.csv").set_index("arm")
        control = cfg["arms"]["control"]
        p0 = float(arms.loc[control, "conversion_rate"])
        m0 = float(arms.loc[control, "mean_spend_among_converters"])
        total0 = float(arms.loc[control, "mean_spend"])

        arm_rows = []
        rows = []
        for treatment in cfg["arms"]["treatments"]:
            p1 = float(arms.loc[treatment, "conversion_rate"])
            m1 = float(arms.loc[treatment, "mean_spend_among_converters"])
            total1 = float(arms.loc[treatment, "mean_spend"])
            total = total1 - total0
            identity_total = p1 * m1 - p0 * m0
            arm_rows.append(
                {
                    "treatment": treatment,
                    "control": control,
                    "p_treat": p1,
                    "p_control": p0,
                    "m_treat": m1,
                    "m_control": m0,
                    "mean_spend_treat": total1,
                    "mean_spend_control": total0,
                    "total_difference": total,
                    "identity_total": identity_total,
                    "identity_residual": total - identity_total,
                }
            )
            for ordering in ("A", "B"):
                c_part, b_part = expected_parts(p0, p1, m0, m1, ordering)
                verify_decomposition_ordering(
                    p0, p1, m0, m1, c_part, b_part, ordering, total=total
                )
                rows.append(
                    {
                        "treatment": treatment,
                        "control": control,
                        "ordering": ordering,
                        "p_treat": p1,
                        "p_control": p0,
                        "m_treat": m1,
                        "m_control": m0,
                        "total_difference": total,
                        "conversion_part": c_part,
                        "basket_part": b_part,
                        "sum_parts": c_part + b_part,
                        "residual": c_part + b_part - total,
                        "conversion_share": c_part / total if total != 0 else np.nan,
                        "basket_share": b_part / total if total != 0 else np.nan,
                        "unit": "USD per randomized row",
                        "note": (
                            "Descriptive identity only. Conversion is post-treatment; "
                            "parts are not causal mediation."
                        ),
                    }
                )

        arm_stats = pd.DataFrame(arm_rows)
        decomp = pd.DataFrame(rows)
        write_csv(arm_stats, "decomposition_arm_stats.csv")
        write_csv(decomp, "decomposition.csv")
        log.log(arm_stats.to_string(index=False))
        log.log(decomp.to_string(index=False))
        summary = {
            "n_rows": int(len(decomp)),
            "orderings": ["A", "B"],
            "max_abs_residual": float(decomp["residual"].abs().max()),
            "max_abs_identity_residual": float(arm_stats["identity_residual"].abs().max()),
            "note": "Descriptive only; not causal mediation.",
            "timestamp_utc": utc_now(),
        }
        dump_json(summary, "decomposition_summary.json")
        log.log("PASS: both orderings verified against arm-level statistics")
    return 0


if __name__ == "__main__":
    sys.exit(main())
