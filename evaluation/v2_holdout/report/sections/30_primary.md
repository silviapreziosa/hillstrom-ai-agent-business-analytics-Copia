## Primary ITT estimates

The confirmatory family contains {{meta.n_tests}} two-sided tests: two treatments against No E-Mail for each of the three outcomes. Binary effects are risk differences in percentage points (pp); spend effects are differences in mean spend in USD per randomized row. Binary intervals are Newcombe hybrid score intervals; spend intervals are Welch intervals. Raw p-values are shown alongside Holm-adjusted p-values.

| Contrast | Outcome | Estimate | 95% CI | Raw p | Holm p |
|---|---|---:|---:|---:|---:|
| Mens E-Mail vs No E-Mail | visit | {{est.mens_visit.diff}} | {{est.mens_visit.ci}} | {{est.mens_visit.p_raw}} | {{est.mens_visit.p_holm}} |
| Mens E-Mail vs No E-Mail | conversion | {{est.mens_conversion.diff}} | {{est.mens_conversion.ci}} | {{est.mens_conversion.p_raw}} | {{est.mens_conversion.p_holm}} |
| Mens E-Mail vs No E-Mail | spend | {{est.mens_spend.diff}} | {{est.mens_spend.ci}} | {{est.mens_spend.p_raw}} | {{est.mens_spend.p_holm}} |
| Womens E-Mail vs No E-Mail | visit | {{est.womens_visit.diff}} | {{est.womens_visit.ci}} | {{est.womens_visit.p_raw}} | {{est.womens_visit.p_holm}} |
| Womens E-Mail vs No E-Mail | conversion | {{est.womens_conversion.diff}} | {{est.womens_conversion.ci}} | {{est.womens_conversion.p_raw}} | {{est.womens_conversion.p_holm}} |
| Womens E-Mail vs No E-Mail | spend | {{est.womens_spend.diff}} | {{est.womens_spend.ci}} | {{est.womens_spend.p_raw}} | {{est.womens_spend.p_holm}} |

Arm-level rates and means provide the raw inputs:

| Arm | Visit rate | Conversion rate | Mean spend | Median spend |
|---|---:|---:|---:|---:|
| No E-Mail | {{arm.no_email.visit_rate}} | {{arm.no_email.conversion_rate}} | {{arm.no_email.spend_mean}} | {{arm.no_email.spend_median}} |
| Mens E-Mail | {{arm.mens.visit_rate}} | {{arm.mens.conversion_rate}} | {{arm.mens.spend_mean}} | {{arm.mens.spend_median}} |
| Womens E-Mail | {{arm.womens.visit_rate}} | {{arm.womens.conversion_rate}} | {{arm.womens.spend_mean}} | {{arm.womens.spend_median}} |

<!-- claim:C05 -->
For Men's E-Mail, the estimated ITT effects are {{est.mens_visit.diff}} for visit, {{est.mens_conversion.diff}} for conversion, and {{est.mens_spend.diff}} for mean spend. The corresponding 95% CIs are {{est.mens_visit.ci}}, {{est.mens_conversion.ci}}, and {{est.mens_spend.ci}}. All three Holm-adjusted p-values are below {{meta.alpha}}.
<!-- /claim -->

<!-- claim:C06 -->
For Women's E-Mail, the estimated ITT effects are {{est.womens_visit.diff}} for visit, {{est.womens_conversion.diff}} for conversion, and {{est.womens_spend.diff}} for mean spend. The corresponding 95% CIs are {{est.womens_visit.ci}}, {{est.womens_conversion.ci}}, and {{est.womens_spend.ci}}. All three Holm-adjusted p-values are below {{meta.alpha}}.
<!-- /claim -->

<!-- claim:C07 -->
All six primary point estimates are positive and all six per-comparison 95% confidence intervals exclude zero. The confidence intervals are not simultaneous and are not widened for Holm adjustment; confirmatory significance is based on the Holm-adjusted p-values, not on interval overlap.
<!-- /claim -->

The spend estimates are differences in mean spend per randomized row, including zeros for non-converters. They are not estimates of spend among converters and are not profit estimates.
