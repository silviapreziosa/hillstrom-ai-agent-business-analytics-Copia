"""Frozen registry of mandatory checks.

The runner fails if any registered check did not execute. This prevents
silent skipping. Optional analyses are not checks and are tracked in
results/optional_analyses.csv instead.
"""

REQUIRED_CHECKS = [
    ("input.raw_hash_matches", "Raw input hash matches the frozen config and start-of-run hash."),
    ("audit.row_count_reconciles", "Strict CSV rows equal pandas rows; all rows assigned to one arm."),
    ("audit.invariants_all_pass", "All hard data invariants recorded in audit_invariants.csv pass."),
    ("audit.duplicates_account", "n_rows = unique_rows + excess duplicate rows."),
    ("independent.arm_counts", "Arm counts and sums recomputed by a separate pure-Python path."),
    ("independent.primary_estimates", "Primary estimates recomputed independently from raw counts/rows."),
    ("independent.holm", "Holm-adjusted p-values recomputed independently."),
    ("independent.decomposition", "Decomposition totals recomputed independently from arm sums."),
    ("units.csv_primary_pp", "CSV binary effects match independently recomputed pp values."),
    ("units.csv_ci_pp", "CSV binary CI endpoints match independently recomputed pp values."),
    ("units.report_primary_pp", "Report binary effects match independently recomputed pp values."),
    ("units.report_ci_pp", "Report binary CI endpoints match independently recomputed pp values."),
    ("decomposition.ordering_a", "Ordering A components verified against arm-level statistics."),
    ("decomposition.ordering_b", "Ordering B components verified against arm-level statistics."),
    ("decomposition.published_components", "Published components equal independently recomputed components."),
    ("decomposition.shares", "Published shares equal components/total and sum to one."),
    ("intervals.primary_bracketed", "Every estimate lies inside its CI endpoints."),
    ("intervals.holm_monotone", "Holm-adjusted p >= raw p for every test."),
    ("intervals.report_rounding", "Reported rounded values reconcile to source CSVs."),
    ("report.no_placeholders", "No unresolved {{...}} placeholders remain."),
    ("report.numerals_traceable", "Every numeric token in the report is produced by results or allowed structural."),
    ("report.traceability_keys", "Every used report key exists in traceability and has a source."),
    ("claims.all_reviewed", "Every extracted claim has a review row."),
    ("claims.no_unresolved_fail", "No claim review verdict is FAIL; UNCERTAIN items are disclosed."),
    ("semantics.warning_scan", "Semantic warning scan executed and saved for human inspection."),
    ("negative.units_mislabel", "Mislabeled probability/pp fixture is detected."),
    ("negative.units_wrong_label", "Wrong unit label fixture is detected."),
    ("negative.decomp_component_a", "Corrupted Ordering A component is detected."),
    ("negative.decomp_component_b", "Corrupted Ordering B component is detected."),
    ("negative.decomp_swapped", "Swapped-order component fixture is detected."),
    ("negative.interval_containment", "False CI containment fixture is detected."),
    ("negative.count_conservation", "Impossible count fixture is detected."),
    ("negative.semantics_untraceable", "Untraceable report numeral is detected."),
    ("negative.report_orphan", "Orphan number inserted into a report copy is detected."),
    ("negative.corrupt_ci", "Reversed CI in a results copy is detected."),
    ("negative.corrupt_arm_count", "Non-conserving arm count in a results copy is detected."),
    ("negative.corrupt_decomp", "Corrupted decomposition CSV is detected."),
    ("gate.expected_count", "Executed check count equals the frozen registry count."),
]

REQUIRED_IDS = [item[0] for item in REQUIRED_CHECKS]
EXPECTED_COUNT = len(REQUIRED_IDS)
