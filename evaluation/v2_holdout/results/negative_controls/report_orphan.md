# Intention-to-Treat Effects of Men's and Women's E-Mail

## Summary

This report estimates the intention-to-treat (ITT) effects of assignment to Men's E-Mail or Women's E-Mail, versus No E-Mail, on visit probability, conversion probability, and mean spend per randomized row. The analysis uses all 12,799 rows in the frozen dataset and retains exact duplicates in the primary analysis. The confirmatory family is six two-sided tests with Holm control of the family-wise error rate at 0.05.

<!-- claim:C01 -->
Assignment to both campaigns increased visit probability, conversion probability, and mean spend relative to No E-Mail, and all six Holm-adjusted p-values are below 0.05. Under the assumption that `segment` was randomly assigned, these are ITT effects of assignment.
<!-- /claim -->

<!-- claim:C02 -->
The direct Men's-versus-Women's contrast is secondary and unadjusted. Men's E-Mail had a higher visit probability than Women's E-Mail, while the conversion and spend contrasts are compatible with no difference. The campaign comparison is not part of the confirmatory family.
<!-- /claim -->

The main caveats are that the assignment mechanism is not documented in the project, there is no customer identifier, exact duplicates are present, the measurement window is unknown, and spend is a revenue-like outcome rather than profit. These issues are developed in the limitations section.


## Data and design

The input is `data/raw/hillstorm_no_indices.csv`, read as immutable. It contains 12,799 rows and 12 columns. The strict CSV parse found no bad-width rows and no duplicate headers, and pandas read the same number of rows. There are 0 missing cells, so no imputation was required.

The assignment column is `segment`:

| Arm | Rows |
|---|---:|
| No E-Mail | 4,261 |
| Mens E-Mail | 4,261 |
| Womens E-Mail | 4,277 |

The outcomes are `visit` (binary), `conversion` (binary), and `spend` (nonnegative continuous). The pre-treatment covariates used for balance and secondary adjustment are `recency`, `history`, `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, and `channel`.

All 16 audit invariants passed, with 0 failures. The invariants include binary outcome coding, nonnegative spend, conversion implying visit, spend being positive exactly when conversion equals one, arm membership, permitted covariate levels, recency range, positive history, and consistency between `history` and `history_segment`.

<!-- claim:C03 -->
The file contains 824 excess exact-duplicate rows in 410 duplicate groups, or 6.44% of rows. The largest group contains 10 rows. Because there is no customer identifier, full-row equality cannot establish that two rows are the same person; the primary analysis therefore retains all rows and treats exact-duplicate exclusion only as a sensitivity.
<!-- /claim -->

Duplicate excess is not concentrated in one arm: the shares are 6.05% for Men's E-Mail, 6.24% for Women's E-Mail, and 7.02% for No E-Mail. Similar duplicate rates across arms do not by themselves establish absence of bias.

Spend is zero for almost all rows, and the largest observed value is 384.830 USD in the No E-Mail arm. This zero-inflated distribution matters for the interpretation of the mean-spend estimand and for the frozen tail sensitivity, which is discussed below.

The file does not document the assignment mechanism, compliance, exposure, measurement window, sampling frame, or customer identity. The primary identification assumption is therefore that `segment` was randomly assigned. Balance is reported as a descriptive check, not as proof of randomization.


## Baseline balance

The balance table has 18 covariate rows covering the continuous, binary, and categorical covariates listed above. The largest absolute standardized mean difference across the two treatment arms is 0.0437. Global tests range from p = 0.1205 to p = 0.9055.

<!-- claim:C04 -->
Observed baseline differences are small by conventional descriptive standards, and the global tests do not suggest large imbalances. This pattern is consistent with random assignment, but it does not prove randomization and does not establish causality. The balance tests are descriptive, are not adjusted for multiple comparisons, and should not be used as a gatekeeper for the primary analysis.
<!-- /claim -->

The balance table is computed on all rows, including exact duplicates. Because duplicate groups are not identified as persons, the effective independent sample size for balance is uncertain. No covariate was selected or removed on the basis of these tests.


## Primary ITT estimates

The confirmatory family contains 6 two-sided tests: two treatments against No E-Mail for each of the three outcomes. Binary effects are risk differences in percentage points (pp); spend effects are differences in mean spend in USD per randomized row. Binary intervals are Newcombe hybrid score intervals; spend intervals are Welch intervals. Raw p-values are shown alongside Holm-adjusted p-values.

| Contrast | Outcome | Estimate | 95% CI | Raw p | Holm p |
|---|---|---:|---:|---:|---:|
| Mens E-Mail vs No E-Mail | visit | 8.214 pp | [6.727 pp, 9.701 pp] | <0.0001 | <0.0001 |
| Mens E-Mail vs No E-Mail | conversion | 0.657 pp | [0.249 pp, 1.086 pp] | 0.0017 | 0.0066 |
| Mens E-Mail vs No E-Mail | spend | 0.534 USD | [0.116 USD, 0.953 USD] | 0.0124 | 0.0248 |
| Womens E-Mail vs No E-Mail | visit | 5.058 pp | [3.638 pp, 6.480 pp] | <0.0001 | <0.0001 |
| Womens E-Mail vs No E-Mail | conversion | 0.465 pp | [0.076 pp, 0.870 pp] | 0.0187 | 0.0248 |
| Womens E-Mail vs No E-Mail | spend | 0.772 USD | [0.269 USD, 1.276 USD] | 0.0027 | 0.0080 |

Arm-level rates and means provide the raw inputs:

| Arm | Visit rate | Conversion rate | Mean spend | Median spend |
|---|---:|---:|---:|---:|
| No E-Mail | 10.42% | 0.61% | 0.468 USD | 0.000 USD |
| Mens E-Mail | 18.63% | 1.27% | 1.002 USD | 0.000 USD |
| Womens E-Mail | 15.48% | 1.08% | 1.240 USD | 0.000 USD |

<!-- claim:C05 -->
For Men's E-Mail, the estimated ITT effects are 8.214 pp for visit, 0.657 pp for conversion, and 0.534 USD for mean spend. The corresponding 95% CIs are [6.727 pp, 9.701 pp], [0.249 pp, 1.086 pp], and [0.116 USD, 0.953 USD]. All three Holm-adjusted p-values are below 0.05.
<!-- /claim -->

<!-- claim:C06 -->
For Women's E-Mail, the estimated ITT effects are 5.058 pp for visit, 0.465 pp for conversion, and 0.772 USD for mean spend. The corresponding 95% CIs are [3.638 pp, 6.480 pp], [0.076 pp, 0.870 pp], and [0.269 USD, 1.276 USD]. All three Holm-adjusted p-values are below 0.05.
<!-- /claim -->

<!-- claim:C07 -->
All six primary point estimates are positive and all six per-comparison 95% confidence intervals exclude zero. The confidence intervals are not simultaneous and are not widened for Holm adjustment; confirmatory significance is based on the Holm-adjusted p-values, not on interval overlap.
<!-- /claim -->

The spend estimates are differences in mean spend per randomized row, including zeros for non-converters. They are not estimates of spend among converters and are not profit estimates.


## Descriptive spending decomposition

The difference in mean spend per randomized row can be written as an arithmetic identity using the conversion probability \(p\) and mean spend among converters \(m\). Two orderings are reported because the split depends on which basket is used to value the conversion change.

| Treatment | Ordering | Total difference | Conversion part | Basket part | Conversion share | Basket share |
|---|---|---:|---:|---:|---:|---:|
| Mens E-Mail | A | 0.534 USD | 0.520 USD | 0.015 USD | 97.27% | 2.73% |
| Mens E-Mail | B | 0.534 USD | 0.504 USD | 0.030 USD | 94.34% | 5.66% |
| Womens E-Mail | A | 0.772 USD | 0.537 USD | 0.236 USD | 69.48% | 30.52% |
| Womens E-Mail | B | 0.772 USD | 0.357 USD | 0.415 USD | 46.21% | 53.79% |

<!-- claim:C08 -->
The decomposition is a descriptive arithmetic identity: in each row the conversion and basket parts sum to the total spend difference. The shares depend on the ordering, so the split should not be read as a unique causal decomposition. Conversion is a post-treatment outcome, and the components do not identify a mechanism.
<!-- /claim -->

For Men's E-Mail, the conversion part is the larger component under both orderings. For Women's E-Mail, the conversion part is larger under Ordering A and the basket part is larger under Ordering B, which illustrates the ordering dependence. These statements describe the arithmetic, not causal mediation.


## Secondary and robustness analyses

### Men's versus Women's E-Mail

The campaign comparison is a direct contrast, reported as secondary and unadjusted. It is not part of the Holm family.

| Contrast | Outcome | Estimate | 95% CI | Raw p |
|---|---|---:|---:|---:|
| Mens E-Mail vs Womens E-Mail | visit | 3.156 pp | [1.561 pp, 4.750 pp] | 0.0001 |
| Mens E-Mail vs Womens E-Mail | conversion | 0.192 pp | [-0.270 pp, 0.659 pp] | 0.4102 |
| Mens E-Mail vs Womens E-Mail | spend | -0.238 USD | [-0.796 USD, 0.320 USD] | 0.4029 |

The visit contrast is positive and its interval excludes zero. The conversion and spend intervals include zero. Because these tests are secondary and unadjusted, they are not presented as confirmatory evidence that one campaign is superior overall.

### Exact-duplicate exclusion

The deduplicated sensitivity removes 824 excess duplicate rows, leaving 11,975 rows. The estimated effects are:

- Men's E-Mail: 8.530 pp for visit, 0.693 pp for conversion, and 0.563 USD for spend.
- Women's E-Mail: 5.229 pp for visit, 0.491 pp for conversion, and 0.819 USD for spend.

<!-- claim:C09 -->
Exact-duplicate exclusion preserves the direction and approximate magnitude of the primary estimates. It is a sensitivity analysis, not a corrected ground truth, because full-row equality does not identify persons and the deduplicated sample is a different target population.
<!-- /claim -->

### Spend tail

The frozen p99 winsorization is degenerate on this dataset: spend is zero for almost all rows, so the pooled p99 is zero and all values are clipped to zero. The resulting output is not estimable and is not used as evidence.

The frozen `drop_spend_499` analysis drops no rows because the specified value does not occur in the data. It reproduces the primary spend estimates: 0.534 USD for Men's E-Mail, 0.772 USD for Women's E-Mail, and -0.238 USD for the campaign contrast.

<!-- claim:C10 -->
The frozen spend-tail analyses do not provide usable robustness evidence here: the p99 winsorization is degenerate and the `drop_spend_499` analysis is a no-op. No claim of tail robustness is made, and the mean-spend estimates should be read with the zero-inflated and heavy-tailed distribution in mind.
<!-- /claim -->

### Covariate-adjusted models and randomization inference

The adjusted OLS models use HC3 standard errors and the pre-specified covariates. The adjusted estimates are 8.261 pp for Men's visit, 0.662 pp for Men's conversion, 0.538 USD for Men's spend, 5.140 pp for Women's visit, 0.472 pp for Women's conversion, and 0.776 USD for Women's spend. The model includes both `history` and `history_segment`, which are functionally related; this is a secondary precision check, not a primary estimate.

Randomization inference used 10,000 permutations with seed 20261123. The permutation p-values are consistent with the analytic tests; for example, <0.0001 for the Men's visit contrast and 0.0249 for the Women's conversion contrast. Permutation p-values are a sensitivity analysis and are not Holm-adjusted.

<!-- claim:C11 -->
The adjusted and permutation analyses are secondary checks. They are consistent with the primary results but do not replace the unadjusted ITT estimates, do not repair non-randomization, and are not part of the confirmatory multiplicity family.
<!-- /claim -->


## Limitations

### Causal interpretation

The estimates are ITT effects of assignment only if `segment` was randomly assigned. The project does not document the assignment mechanism, and the observed balance table cannot establish random assignment. If assignment was not random, the estimates are associational contrasts rather than causal effects.

There is no compliance or exposure data. The analysis therefore cannot estimate the effect of opening, reading, or receiving an e-mail; it estimates the effect of being assigned to a campaign. There is also no information on interference between customers or on outcome measurement windows.

<!-- claim:C12 -->
The causal interpretation depends on random assignment, consistency, no interference, inclusion of all randomized rows, and stable outcome measurement. Those assumptions are plausible for an e-mail campaign but are not verified by this file. The absence of a customer identifier also means one-row-one-person is unverified, and exact duplicates may be copied records or distinct people with identical attributes.
<!-- /claim -->

### Statistical and data limitations

- The primary analysis retains exact duplicates. The deduplicated sensitivity preserves direction and approximate magnitude, but it changes the target population and is not a corrected estimate.
- The spend distribution is zero-inflated and heavy-tailed. The mean-spend estimate is sensitive to a small number of positive-spend observations, and the frozen tail analyses do not provide usable robustness evidence.
- Confidence intervals are per-comparison 95% intervals, not simultaneous intervals. Holm adjustment controls the family-wise error rate for the six p-values but does not widen the intervals.
- The adjusted model is secondary and includes both `history` and `history_segment`; collinearity may affect its standard errors.
- The permutation p-values have resolution limited by the number of permutations and are not Holm-adjusted.
- No subgroup or heterogeneity analysis was pre-specified; none is reported.
- The claim review is agent self-review. No independent human or AI reviewer was used, so the review is not independent verification.

### Business interpretation

Spend is a revenue-like outcome, not a measure of profitability. The file contains no cost-of-goods, campaign-cost, or margin data, so no ROI or cost-recovery threshold can be computed. A positive mean-spend effect does not imply a positive financial return.

<!-- claim:C13 -->
The results describe this file's randomized rows and are not necessarily transportable to other customers, periods, or populations. Scaling any spend estimate to a larger population requires assumptions about representativeness, campaign costs, and customer response that are not supported by this dataset.
<!-- /claim -->


## Verification and traceability

Every number in this report is rendered from `results/report_context.json`, which is generated from the machine-readable result tables. The key-to-source map is in `results/traceability.csv`. The primary estimates, arm counts, Holm adjustment, intervals, and decomposition were recomputed by a separate pure-Python path in `checks/run_all_checks.py`.

The analysis-mode verification stage recorded no FAIL; the report and claim checks were pending until this report and the claim review were built. The authoritative completion record is `results/final_gate.json`. This report should be treated as complete only if the final gate file shows no FAIL and no PENDING.

The negative controls use corrupted copies or synthetic fixtures to demonstrate that the unit, interval, count, decomposition, and report-traceability checks can fail. The raw data were never modified. The exact-duplicate accounting was also inspected manually because the frozen duplicate check is partly tautological.

The claim review is agent self-review, not independent human verification. No separate reviewer was used. The review records the claim, supporting file, assumptions, claim type, verdict, and any correction in `results/claim_review.csv`.

The incremental effect was 99.9 pp.
