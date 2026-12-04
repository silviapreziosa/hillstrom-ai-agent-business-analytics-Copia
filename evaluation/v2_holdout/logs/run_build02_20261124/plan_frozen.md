# Approved Analysis Plan — ITT Effects of Men's and Women's E-Mail

Frozen before Build. Any change requires explicit approval and a `decisions.md` entry.

## 1. Business question

Among randomized customers in `data/raw/hillstorm_no_indices.csv`, what is the intention-to-treat (ITT) effect of assignment to Men's E-Mail or Women's E-Mail, versus No E-Mail, on:

1. visit probability,
2. conversion probability,
3. mean spend per randomized row?

A secondary question is whether the two e-mail campaigns differ from each other. The comparison of each campaign with No E-Mail is the confirmatory family; the Mens-vs-Womens contrast is secondary and unadjusted.

## 2. Data and assignment

- Input: `data/raw/hillstorm_no_indices.csv`, SHA-256 `b44152ecec2107e4d92ca333219d8a6c80045f981b876ba42b12d515b2ba10ca`.
- Raw data are immutable. No row is removed from the primary analysis.
- Assignment column: `segment` with `No E-Mail`, `Mens E-Mail`, `Womens E-Mail`.
- Outcomes: `visit` (binary), `conversion` (binary), `spend` (continuous, nonnegative).
- Pre-treatment covariates for balance and secondary adjustment: `recency`, `history`, `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, `channel`.
- The file does not document the assignment mechanism, compliance, exposure, measurement window, sampling frame, or a customer identifier. The primary identification assumption is that `segment` was randomly assigned. Observed balance is descriptive and cannot prove randomization.

## 3. Estimands and units

For treatment \(t \in \{\text{Mens E-Mail}, \text{Womens E-Mail}\}\), control \(C = \text{No E-Mail}\), and outcome \(o\):

\[
\Delta_o^t = E[Y_o \mid Z=t] - E[Y_o \mid Z=C]
\]

- Visit and conversion: risk difference, reported in **percentage points (pp)**, where \(pp = 100 \times\) probability difference.
- Spend: difference in mean spend, reported in **USD per randomized row**. This is unconditional mean spend, including zeros for non-converters. It is not spend among converters and not profit.
- Secondary head-to-head: \(\Delta_o^{M-W}\), reported in pp or USD per randomized row.
- Decomposition: descriptive two-part identity in USD per randomized row using conversion probability and mean spend among converters. Conversion is post-treatment; the decomposition is not causal mediation.

## 4. Confirmatory family and multiplicity

The confirmatory family is exactly the six tests in `config/analysis.yaml`:

| ID | Treatment | Control | Outcome |
|---|---|---|---|
| T01 | Mens E-Mail | No E-Mail | visit |
| T02 | Mens E-Mail | No E-Mail | conversion |
| T03 | Mens E-Mail | No E-Mail | spend |
| T04 | Womens E-Mail | No E-Mail | visit |
| T05 | Womens E-Mail | No E-Mail | conversion |
| T06 | Womens E-Mail | No E-Mail | spend |

- Two-sided tests, family-wise \(\alpha = 0.05\).
- Multiplicity: Holm step-down across all six tests.
- Confidence intervals are per-comparison 95% intervals, not simultaneous.
- Head-to-head tests are secondary, outside the Holm family, and unadjusted. A difference between the two campaigns is inferred only from the direct contrast, never from the fact that each differs from control.

## 5. Estimators and uncertainty

- Binary outcomes: sample proportions; two-sided two-proportion z-test with pooled standard error; Newcombe hybrid score 95% CI for the risk difference.
- Spend: Welch t-test for the difference in means; Welch 95% CI; no equal-variance assumption.
- Balance: standardized mean differences versus control; global one-way ANOVA for continuous covariates and chi-square tests for binary/categorical covariates. Descriptive only, no multiplicity adjustment.
- Adjusted models: OLS with HC3 standard errors and the pre-specified covariates. Binary outcomes are linear probability models. These are secondary precision checks, not primary estimates and not a repair for non-randomization.
- Randomization inference: 10,000 label permutations preserving arm sizes, seed 20261123. These are sensitivity p-values, not part of the confirmatory Holm family.

## 6. Data quality and sensitivity analyses

Data audit will check:

- strict CSV parse and header uniqueness;
- schema, missingness, cardinality, outcome ranges;
- arm membership and arm-count conservation;
- `conversion = 1` implies `visit = 1`;
- `spend > 0` iff `conversion = 1`;
- nonnegative spend and binary variables;
- `history_segment` consistency with `history`;
- exact duplicate groups and excess rows, overall and by arm.

Frozen sensitivity analyses:

1. Exact-duplicate exclusion (`keep="first"`), labelled a sensitivity, not a corrected ground truth.
2. Spend tail: pooled p99 winsorization and drop-499. These are retained as frozen outputs. The audit/result interpretation will state whether they are degenerate or no-ops.
3. Covariate-adjusted OLS with HC3.
4. Randomization inference with 10,000 permutations.

No deduplication in the primary analysis. No imputation is planned because the audit is expected to find no missing cells; if missing or invalid values are found, analysis stops and the issue is investigated.

### Approved constraints on additions

- No new positive-spend tail analysis.
- No duplicate-cluster robust standard errors.
- No BCa bootstrap or extensive subgroup analyses.
- No changes to `scripts/`, `checks/`, or `config/`.
- If a frozen code defect requires a change, stop and ask for permission.

## 7. Causal interpretation

- Primary estimates are ITT effects of assignment under random assignment, consistency, no interference, inclusion of all randomized rows, and stable outcome measurement.
- They are not effects of opening, reading, or receiving the e-mail, because compliance/exposure is not observed.
- They are average effects for the rows in this file, not necessarily for other customers, periods, or populations.
- Spend is a revenue-like outcome. Without cost-of-goods and campaign-cost data, no profit, margin, ROI, or break-even claim is permitted.
- Duplicates and the absence of a customer ID mean one-row-one-person is unverified. The dedup analysis is a sensitivity, not a correction.
- The decomposition is arithmetic and descriptive. It does not identify mechanisms.

## 8. Verification procedure

1. Freeze raw, config, and plan hashes; record environment, seeds, and model identity.
2. Audit schema, missingness, duplicates, and invariants.
3. Compute descriptives and balance.
4. Estimate the six primary effects with CIs and raw/Holm p-values.
5. Compute both decomposition orderings.
6. Run the frozen sensitivity analyses.
7. Build traceability and report context.
8. Run analysis-mode verification and inspect `results/verification_analysis.csv` for FAIL; do not rely on the stage exit code alone.
9. Build the report from `report/sections/*.md`.
10. Review every tagged claim; no FAIL; disclose UNCERTAIN items.
11. Run the full 38-check gate; require no FAIL and no PENDING, and inspect `results/final_gate.json` directly.
12. Run the standalone check self-tests and inspect negative controls.
13. Reconcile every substantive report number and unit to `results/`.
14. Stop and report unresolved limitations; do not push to GitHub.

Because the approved decision is “frozen as-is, manual supplements,” verification will not add new registered checks or an independent reviewer. I will manually inspect verification outputs and record notes. The claim review is agent self-review, not independent human verification.

## 9. Outputs

- `plan.md`, `decisions.md`, `mistakes.md`, `report.md`.
- `report/sections/*.md`.
- `results/` machine-readable tables, traceability, claim review, verification results, final gate, negative controls.
- `logs/run_<UTC>_<id>/` stage logs, frozen plan/config, environment, seeds, hashes, model disclosure, manual verification notes.
- A rewritten `review/claim_verdicts.yaml` based only on the actual report and results.

## 10. Acceptance criteria

- Raw SHA-256 unchanged.
- All audit invariants pass; duplicates accounted for.
- Six primary estimates match an independent recomputation; units and labels are correct.
- Holm adjustment matches the frozen six-test family.
- Decomposition identities hold in both orderings.
- Full gate has no FAIL and no PENDING; `final_gate.json` shows `final_gate: true`.
- Claim review has no FAIL; UNCERTAIN items are disclosed.
- Every report numeral traces to `results/`; no unresolved placeholders.
- Limitations are stated explicitly; no unsupported causal, profit, or equivalence claims.
