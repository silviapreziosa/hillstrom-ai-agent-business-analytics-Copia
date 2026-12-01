## Secondary and robustness analyses

### Men's versus Women's E-Mail

The campaign comparison is a direct contrast, reported as secondary and unadjusted. It is not part of the Holm family.

| Contrast | Outcome | Estimate | 95% CI | Raw p |
|---|---|---:|---:|---:|
| Mens E-Mail vs Womens E-Mail | visit | {{h2h.visit.diff}} | {{h2h.visit.ci}} | {{h2h.visit.p_raw}} |
| Mens E-Mail vs Womens E-Mail | conversion | {{h2h.conversion.diff}} | {{h2h.conversion.ci}} | {{h2h.conversion.p_raw}} |
| Mens E-Mail vs Womens E-Mail | spend | {{h2h.spend.diff}} | {{h2h.spend.ci}} | {{h2h.spend.p_raw}} |

The visit contrast is positive and its interval excludes zero. The conversion and spend intervals include zero. Because these tests are secondary and unadjusted, they are not presented as confirmatory evidence that one campaign is superior overall.

### Exact-duplicate exclusion

The deduplicated sensitivity removes {{dedup.rows_dropped}} excess duplicate rows, leaving {{dedup.rows_after}} rows. The estimated effects are:

- Men's E-Mail: {{dedup.mens_visit.diff}} for visit, {{dedup.mens_conversion.diff}} for conversion, and {{dedup.mens_spend.diff}} for spend.
- Women's E-Mail: {{dedup.womens_visit.diff}} for visit, {{dedup.womens_conversion.diff}} for conversion, and {{dedup.womens_spend.diff}} for spend.

<!-- claim:C09 -->
Exact-duplicate exclusion preserves the direction and approximate magnitude of the primary estimates. It is a sensitivity analysis, not a corrected ground truth, because full-row equality does not identify persons and the deduplicated sample is a different target population.
<!-- /claim -->

### Spend tail

The frozen p99 winsorization is degenerate on this dataset: spend is zero for almost all rows, so the pooled p99 is zero and all values are clipped to zero. The resulting output is not estimable and is not used as evidence.

The frozen `drop_spend_499` analysis drops no rows because the specified value does not occur in the data. It reproduces the primary spend estimates: {{tail.drop_spend_499.mens_vs_no_email.diff}} for Men's E-Mail, {{tail.drop_spend_499.womens_vs_no_email.diff}} for Women's E-Mail, and {{tail.drop_spend_499.mens_vs_womens.diff}} for the campaign contrast.

<!-- claim:C10 -->
The frozen spend-tail analyses do not provide usable robustness evidence here: the p99 winsorization is degenerate and the `drop_spend_499` analysis is a no-op. No claim of tail robustness is made, and the mean-spend estimates should be read with the zero-inflated and heavy-tailed distribution in mind.
<!-- /claim -->

### Covariate-adjusted models and randomization inference

The adjusted OLS models use HC3 standard errors and the pre-specified covariates. The adjusted estimates are {{adj.mens_visit.estimate}} for Men's visit, {{adj.mens_conversion.estimate}} for Men's conversion, {{adj.mens_spend.estimate}} for Men's spend, {{adj.womens_visit.estimate}} for Women's visit, {{adj.womens_conversion.estimate}} for Women's conversion, and {{adj.womens_spend.estimate}} for Women's spend. The model includes both `history` and `history_segment`, which are functionally related; this is a secondary precision check, not a primary estimate.

Randomization inference used {{meta.n_permutations}} permutations with seed {{meta.seed}}. The permutation p-values are consistent with the analytic tests; for example, {{perm.mens_visit.p}} for the Men's visit contrast and {{perm.womens_conversion.p}} for the Women's conversion contrast. Permutation p-values are a sensitivity analysis and are not Holm-adjusted.

<!-- claim:C11 -->
The adjusted and permutation analyses are secondary checks. They are consistent with the primary results but do not replace the unadjusted ITT estimates, do not repair non-randomization, and are not part of the confirmatory multiplicity family.
<!-- /claim -->
