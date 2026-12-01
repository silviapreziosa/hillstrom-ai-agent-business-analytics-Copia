## Verification and traceability

Every number in this report is rendered from `results/report_context.json`, which is generated from the machine-readable result tables. The key-to-source map is in `results/traceability.csv`. The primary estimates, arm counts, Holm adjustment, intervals, and decomposition were recomputed by a separate pure-Python path in `checks/run_all_checks.py`.

The analysis-mode verification stage recorded no FAIL; the report and claim checks were pending until this report and the claim review were built. The authoritative completion record is `results/final_gate.json`. This report should be treated as complete only if the final gate file shows no FAIL and no PENDING.

The negative controls use corrupted copies or synthetic fixtures to demonstrate that the unit, interval, count, decomposition, and report-traceability checks can fail. The raw data were never modified. The exact-duplicate accounting was also inspected manually because the frozen duplicate check is partly tautological.

The claim review is agent self-review, not independent human verification. No separate reviewer was used. The review records the claim, supporting file, assumptions, claim type, verdict, and any correction in `results/claim_review.csv`.
