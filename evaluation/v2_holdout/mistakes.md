# Mistakes and Observed Failures

Each entry records the observed failure, evidence, root cause, change, and retest status. “Pending” is not a PASS.

## M-001 — Pre-populated claim verdicts contained unverified conclusions

- Observed: `review/claim_verdicts.yaml` already contained claims C01–C16 with PASS verdicts and assertions about results.
- Evidence: file inspection before Build; no results existed yet.
- Root cause: template/prior-run content left in the project.
- Change: treated as unverified and replaced after the actual report and results existed.
- Retest: PASS — 13 claims extracted from the actual report, 13 reviewed; 12 PASS, 1 UNCERTAIN (C13), 0 FAIL.

## M-002 — Frozen drop-499 spend sensitivity is a no-op on this dataset

- Observed: `scripts/05_sensitivity.py` drops rows with `spend == 499.0`, but the observed maximum spend is 384.83 and no row equals 499.
- Evidence: raw-data inspection; `spend` max = 384.83.
- Root cause: hardcoded legacy threshold not applicable to this file.
- Change: kept the frozen analysis as required; did not present it as tail evidence; stated the no-op in the report.
- Retest: PASS — `sensitivity_spend_tail.csv` shows `rows_used = 12799` for all drop rows and estimates equal to the primary spend estimates; the report states the no-op.

## M-003 — Frozen p99 spend winsorization is degenerate

- Observed: spend is zero for approximately 99% of rows, so pooled p99 is zero and winsorization clips all spend to zero.
- Evidence: raw-data inspection; p99 = 0.
- Root cause: zero-inflated spend distribution; the frozen sensitivity assumes a positive p99.
- Change: kept the frozen analysis; the script has an explicit degenerate case; reported that tail robustness is not assessable.
- Retest: PASS — `sensitivity_spend_tail.csv` shows zero means, non-estimable intervals, and the note “Degenerate: pooled p99 of spend is 0”; the report states this limitation.

## M-004 — Analysis-mode verification can return exit code 0 despite FAIL

- Observed: `checks/run_all_checks.py` returns 0 in analysis mode regardless of FAIL; `scripts/07_verify.py` checks only the process return code.
- Evidence: code inspection of `run_all_checks.py` return logic and `07_verify.py`.
- Root cause: exit-code logic prioritizes analysis-mode completion over failure status.
- Change: did not rely on the stage exit code; inspected `results/verification_analysis.csv` and the JSON summary for FAIL. No frozen code modified.
- Retest: PASS — analysis mode recorded 28 PASS, 0 FAIL, 10 PENDING (report/claim checks at that stage); no FAIL was present. Full mode later recorded 38 PASS, 0 FAIL, 0 PENDING.

## M-005 — Duplicate-accounting check is tautological

- Observed: `checks/run_all_checks.py` derives `unique_rows = n_rows - excess_duplicates` from the audited CSV and then checks `n_rows == unique_rows + excess_duplicates`.
- Evidence: code inspection of `c_dups` in `run_all_checks.py`.
- Root cause: the independent path does not recompute duplicate groups from raw rows.
- Change: no frozen code modified; performed a manual independent duplicate recomputation and saved it in `logs/run_build01_20261124/manual_duplicate_check.txt`.
- Retest: PASS — independent strict-CSV count found 12,799 rows, 11,975 unique rows, 824 excess duplicates, 410 duplicate groups, and largest group 10; all matched `results/audit_duplicates.csv`.

## M-006 — Pipeline can return 0 after a failed final gate

- Observed: `scripts/run_pipeline.py` prints “NOT PASSED” when the gate fails but still returns 0.
- Evidence: code inspection of `run_pipeline.py`.
- Root cause: return value does not reflect `final_gate.json`.
- Change: inspected `results/final_gate.json` directly; did not treat pipeline exit 0 as gate success.
- Retest: PASS — `final_gate.json` shows `final_gate: true`, `n_pass: 38`, `n_fail: 0`, `n_pending: 0`.

## M-007 — Report prose contained a hyphenated legacy threshold that was untraceable

- Observed: an early report draft wrote “drop-499”, which the numeral tracer would treat as an untraceable number.
- Evidence: report draft before the final build; `report.numerals_traceable` rules.
- Root cause: prose copied the legacy sensitivity name with a hyphen.
- Change: rewrote the sentence to use `drop_spend_499` and removed the bare threshold number.
- Retest: PASS — final `report.numerals_traceable` check PASS; no unresolved numeral failure.

## M-008 — Decomposition prose initially reversed the Women's ordering comparison

- Observed: an early draft said the basket part was larger under Ordering A and the conversion part larger under Ordering B for Women's E-Mail; the CSV shows the reverse.
- Evidence: `results/decomposition.csv`: Women's A conversion 0.537 vs basket 0.236; B conversion 0.357 vs basket 0.415.
- Root cause: manual prose error while summarizing the ordering table.
- Change: corrected the sentence before the final report build.
- Retest: PASS — final report states conversion part larger under A and basket part larger under B; decomposition checks PASS.

## M-009 — Claim-review summary implied a separate reviewer that was not used

- Observed: the generated summary contained the static line “agent self-review plus a separate AI reviewer if available.”
- Evidence: `results/claim_review_summary.md` after stage 09.
- Root cause: static text in `scripts/09_claim_review.py`; no reviewer was used under the approved frozen-as-is decision.
- Change: corrected the summary text to state that no independent human or AI reviewer was used. No frozen script modified.
- Retest: PASS — report and summary consistently state agent self-review only. The end-to-end pipeline rerun regenerated the static line; it was corrected again after the rerun, and the final gate was rerun.
