## Baseline balance

The balance table has {{balance.n_rows}} covariate rows covering the continuous, binary, and categorical covariates listed above. The largest absolute standardized mean difference across the two treatment arms is {{balance.max_abs_smd}}. Global tests range from p = {{balance.global_p_min}} to p = {{balance.global_p_max}}.

<!-- claim:C04 -->
Observed baseline differences are small by conventional descriptive standards, and the global tests do not suggest large imbalances. This pattern is consistent with random assignment, but it does not prove randomization and does not establish causality. The balance tests are descriptive, are not adjusted for multiple comparisons, and should not be used as a gatekeeper for the primary analysis.
<!-- /claim -->

The balance table is computed on all rows, including exact duplicates. Because duplicate groups are not identified as persons, the effective independent sample size for balance is uncertain. No covariate was selected or removed on the basis of these tests.
