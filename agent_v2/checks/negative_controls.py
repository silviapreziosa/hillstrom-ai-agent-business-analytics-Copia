"""Falsifiable negative controls run against corrupted copies/fixtures.

Raw data is never modified. All fixtures live under results/negative_controls/.
Each control must produce the expected failure; a control that passes is a
failure of the control itself.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from check_counts import check_count_conservation
from check_decomposition import expected_parts, verify_decomposition_ordering
from check_intervals import check_containment_claim, check_interval
from check_semantics import check_report_numerals
from check_units import check_percentage_points, check_reported_pp


def _expect_failure(fn, exc_types=(AssertionError, ValueError)):
    try:
        fn()
    except exc_types as exc:
        return True, f"detected: {type(exc).__name__}: {exc}"
    return False, "NOT DETECTED"


def run_negative_controls(results_dir: Path, report_path: Path, context_values, include_report=True):
    out_dir = results_dir / "negative_controls"
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []

    def record(check_id, passed, detail, evidence=""):
        records.append(
            {"check_id": check_id, "passed": passed, "detail": detail, "evidence": evidence}
        )

    # Positive control: correct unit must be accepted.
    try:
        check_percentage_points(0.04, 4.0)
        record("control.units_correct", True, "correct 0.04 -> 4.0 pp accepted", "")
    except Exception as exc:  # pragma: no cover - only on broken checker
        record("control.units_correct", False, f"correct value rejected: {exc}", "")

    passed, detail = _expect_failure(lambda: check_percentage_points(0.04, 0.04))
    record("negative.units_mislabel", passed, detail, "inline fixture: 0.04 labelled 0.04 pp")

    passed, detail = _expect_failure(lambda: check_reported_pp(0.04, "4.000 USD"))
    record("negative.units_wrong_label", passed, detail, "inline fixture: 4.000 USD for a proportion")

    p0, p1, m0, m1 = 0.01, 0.02, 100.0, 120.0
    a_c, a_b = expected_parts(p0, p1, m0, m1, "A")
    b_c, b_b = expected_parts(p0, p1, m0, m1, "B")
    total = p1 * m1 - p0 * m0

    passed, detail = _expect_failure(
        lambda: verify_decomposition_ordering(p0, p1, m0, m1, a_c + 0.5, a_b, "A", total=total)
    )
    record("negative.decomp_component_a", passed, detail, "inline fixture: Ordering A conversion + 0.5")

    passed, detail = _expect_failure(
        lambda: verify_decomposition_ordering(p0, p1, m0, m1, b_c, b_b + 0.5, "B", total=total)
    )
    record("negative.decomp_component_b", passed, detail, "inline fixture: Ordering B basket + 0.5")

    passed, detail = _expect_failure(
        lambda: verify_decomposition_ordering(p0, p1, m0, m1, a_c, a_b, "B", total=total)
    )
    record("negative.decomp_swapped", passed, detail, "inline fixture: Ordering A components labelled B")

    passed, detail = _expect_failure(lambda: check_containment_claim(0.0, 10.0, -1.0, 8.0))
    record("negative.interval_containment", passed, detail, "inline fixture: [-1,8] claimed inside [0,10]")

    passed, detail = _expect_failure(lambda: check_count_conservation({"a": 2, "b": 3}, 6))
    record("negative.count_conservation", passed, detail, "inline fixture: parts 2+3 vs total 6")

    passed, detail = _expect_failure(
        lambda: check_report_numerals("The effect was 99.9 pp.", ["4.0 pp"])
    )
    record("negative.semantics_untraceable", passed, detail, "inline fixture: 99.9 pp not in context")

    # Corrupted report copy with an orphan number.
    orphan_path = out_dir / "report_orphan.md"
    if not include_report:
        record("negative.report_orphan", None, "PENDING: requires final report", "")
    elif report_path.exists():
        text = report_path.read_text(encoding="utf-8")
        orphan_path.write_text(text + "\nThe incremental effect was 99.9 pp.\n", encoding="utf-8")
        passed, detail = _expect_failure(
            lambda: check_report_numerals(
                orphan_path.read_text(encoding="utf-8"),
                context_values,
                structural_allowlist=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 95, 0.05, 10000),
            )
        )
    else:
        passed, detail = False, "report missing; cannot run orphan control"
    record("negative.report_orphan", passed, detail, str(orphan_path.relative_to(results_dir.parent)))

    # Corrupted CI copy.
    est = pd.read_csv(results_dir / "estimates_primary.csv")
    bad_ci = est.copy()
    bad_ci.loc[0, ["ci_lo", "ci_hi"]] = [bad_ci.loc[0, "ci_hi"], bad_ci.loc[0, "ci_lo"]]
    bad_ci_path = out_dir / "estimates_primary_bad_ci.csv"
    bad_ci.to_csv(bad_ci_path, index=False)
    passed, detail = _expect_failure(
        lambda: check_interval(
            bad_ci.loc[0, "ci_lo"], bad_ci.loc[0, "diff"], bad_ci.loc[0, "ci_hi"], "corrupt CI"
        )
    )
    record("negative.corrupt_ci", passed, detail, str(bad_ci_path.relative_to(results_dir.parent)))

    # Corrupted arm count copy.
    arms = pd.read_csv(results_dir / "arm_counts.csv")
    total_rows = int(arms["n"].sum())
    bad_arms = arms.copy()
    bad_arms.loc[0, "n"] = int(bad_arms.loc[0, "n"]) - 1
    bad_arms_path = out_dir / "arm_counts_bad.csv"
    bad_arms.to_csv(bad_arms_path, index=False)
    parts = {r["arm"]: int(r["n"]) for _, r in bad_arms.iterrows()}
    passed, detail = _expect_failure(lambda: check_count_conservation(parts, total_rows))
    record("negative.corrupt_arm_count", passed, detail, str(bad_arms_path.relative_to(results_dir.parent)))

    # Corrupted decomposition copy.
    decomp = pd.read_csv(results_dir / "decomposition.csv")
    bad_decomp = decomp.copy()
    bad_decomp.loc[0, "conversion_part"] = bad_decomp.loc[0, "conversion_part"] + 0.5
    bad_decomp_path = out_dir / "decomposition_bad.csv"
    bad_decomp.to_csv(bad_decomp_path, index=False)
    r = bad_decomp.iloc[0]
    passed, detail = _expect_failure(
        lambda: verify_decomposition_ordering(
            r["p_control"],
            r["p_treat"],
            r["m_control"],
            r["m_treat"],
            r["conversion_part"],
            r["basket_part"],
            r["ordering"],
            total=r["total_difference"],
        )
    )
    record("negative.corrupt_decomp", passed, detail, str(bad_decomp_path.relative_to(results_dir.parent)))

    return records
