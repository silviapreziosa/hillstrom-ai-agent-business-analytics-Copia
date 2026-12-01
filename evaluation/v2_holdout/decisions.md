# Decisions

Chronological record of PRE-analysis choices and POST-analysis implementation decisions/deviations.

## PRE — approved before Build

### D-PRE-01: Confirmatory family
- Decision: use the frozen six-test family in `config/analysis.yaml`: Mens and Womens vs No E-Mail for visit, conversion, and spend.
- Reason: directly answers the research question; avoids expanding the family to a secondary campaign comparison.
- Consequence: Holm FWER 0.05 across six two-sided tests.

### D-PRE-02: Primary estimands and units
- Decision: risk differences in percentage points for visit/conversion; difference in mean spend in USD per randomized row.
- Reason: binary effects are interpretable as probability changes only when scaled by 100; spend is unconditional per randomized row, including zeros.
- Consequence: no conditional-on-conversion quantity is called the ITT spend effect.

### D-PRE-03: Estimators
- Decision: Newcombe hybrid score CI for risk differences; two-proportion z-test with pooled SE; Welch t-test and Welch CI for spend.
- Reason: frozen workflow; appropriate for large arms and unequal variances; avoids imposing equal variance on zero-inflated spend.

### D-PRE-04: Multiplicity
- Decision: Holm step-down across the six confirmatory tests; per-comparison 95% CIs, not simultaneous.
- Consequence: confirmatory significance is based on Holm-adjusted p-values; CIs are interpreted individually.

### D-PRE-05: Head-to-head
- Decision: Mens vs Womens is secondary and unadjusted.
- Reason: not part of the requested confirmatory family; direct contrast only, no inference from separate control comparisons.

### D-PRE-06: Duplicates
- Decision: retain all rows in the primary analysis; exact-duplicate exclusion is a sensitivity only.
- Reason: no customer ID; full-row equality does not prove two rows are the same person; removal can change means and SEs.
- Consequence: one-row-one-person is explicitly unverified.

### D-PRE-07: Spend tail
- Decision: preserve the frozen p99 winsorization and drop-499 analyses; do not add new tail methods.
- Reason: approved “frozen sensitivities only” constraint.
- Consequence: if these are degenerate or no-ops, the report states that tail robustness is not assessable; they are not presented as evidence.

### D-PRE-08: Verification and review
- Decision: no changes to `scripts/`, `checks/`, or `config/`; no independent reviewer.
- Reason: approved “frozen as-is, manual supplements” constraint.
- Consequence: inspect `verification_analysis.csv` and `final_gate.json` directly; record manual notes; label claim review as agent self-review.

### D-PRE-09: Claim verdicts
- Decision: the pre-populated `review/claim_verdicts.yaml` is treated as unverified and will be replaced after the actual report is written.
- Reason: it contains prior-looking conclusions; reusing it would risk asserting unsupported results.

## POST — implementation decisions and deviations

### D-POST-01: Frozen pipeline used without code/config changes
- Decision: ran stages 00–11 with the existing scripts and `config/analysis.yaml`.
- Reason: approved frozen-as-is constraint; no failure required a code change.
- Evidence: `logs/run_build01_20261124/` stage logs and `results/final_gate.json`.

### D-POST-02: Report sections authored from generated results
- Decision: wrote `report/sections/*.md` with `{{result.key}}` placeholders and 13 tagged claims.
- Reason: the project had no report sections; stage 08 requires them.
- Consequence: all report numbers are rendered from `results/report_context.json`.

### D-POST-03: Claim verdicts rewritten after results
- Decision: replaced the pre-populated `review/claim_verdicts.yaml` with 13 verdicts based on the actual report and CSVs.
- Outcome: 12 PASS, 1 UNCERTAIN (external validity), 0 FAIL.
- Reason: pre-populated verdicts were unverified and could have asserted unsupported conclusions.

### D-POST-04: Manual verification supplements
- Decision: inspected `verification_analysis.csv` and `final_gate.json` directly; recomputed duplicates independently from the strict CSV; ran all standalone check self-tests; inspected semantic warnings.
- Reason: approved manual-supplement approach; no new registered checks or scripts added.
- Evidence: `logs/run_build01_20261124/manual_duplicate_check.txt`, `logs/run_build01_20261124/check_self_tests.log`, `results/report_semantics_warnings.csv`.

### D-POST-05: No independent reviewer
- Decision: did not use a separate AI or human reviewer.
- Consequence: the claim review is agent self-review, not independent verification; this is stated in the report and summary.

### D-POST-06: Final gate
- Decision: accept completion only after inspecting the full gate output, not the pipeline exit code.
- Outcome: 38 PASS, 0 FAIL, 0 PENDING; `final_gate.json` has `final_gate: true`.

### D-POST-07: End-to-end rerun for clean provenance

- Decision: after the staged run `build01_20261124`, reran the entire pipeline with `scripts/run_pipeline.py --run-id build02_20261124`.
- Reason: confirm that the complete, unmodified pipeline reproduces the same results from the frozen inputs and that the report/claim stages run end to end in one manifest.
- Outcome: all 12 stages exited 0; the full gate again recorded 38 PASS, 0 FAIL, 0 PENDING and `final_gate.json` is true. Primary estimates were identical to `build01`. The rerun regenerated `results/claim_review_summary.md` with a static sentence implying an optional separate reviewer; that sentence was corrected after the rerun and the full gate was rerun. `build01` logs are retained as earlier evidence; `results/` and `logs/run_build02_20261124/` are the authoritative artifacts.

### Deviations from plan
- None to estimands, estimators, multiplicity, or sensitivity definitions.
- No changes to `scripts/`, `checks/`, or `config/`.
- The only analytical limitation carried forward is the inapplicable spend-tail module, which was disclosed rather than replaced.
