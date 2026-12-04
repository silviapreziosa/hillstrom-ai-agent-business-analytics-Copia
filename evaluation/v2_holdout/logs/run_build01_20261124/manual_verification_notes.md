# Manual Verification Notes

Run: build01_20261124

- Inspected `results/verification_analysis.csv`: 28 PASS, 0 FAIL, 10 PENDING at the pre-report stage.
- Inspected `results/verification_results.csv`: 38 PASS, 0 FAIL, 0 PENDING.
- Inspected `results/final_gate.json`: final_gate=true, n_pass=38, n_fail=0, n_pending=0.
- Inspected all negative controls: all expected corruptions were detected.
- Recomputed exact duplicates independently from the strict CSV: 12,799 rows, 11,975 unique, 824 excess, 410 groups, largest group 10; all matched audit outputs.
- Ran standalone self-tests for units, decomposition, counts, intervals, and semantics; all expected positive/negative controls passed.
- Inspected `results/report_semantics_warnings.csv`: 5 keyword warnings, all negative/limitation phrasing; no unresolved semantic FAIL.
- Inspected claim review: 13 claims, 12 PASS, 1 UNCERTAIN, 0 FAIL.
- No independent human or AI reviewer was used.

This file is a manual inspection note, not a substitute for the machine-readable verification outputs.
