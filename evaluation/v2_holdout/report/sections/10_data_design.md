## Data and design

The input is `data/raw/hillstorm_no_indices.csv`, read as immutable. It contains {{audit.n_rows}} rows and {{audit.n_columns}} columns. The strict CSV parse found no bad-width rows and no duplicate headers, and pandas read the same number of rows. There are {{audit.n_missing_cells}} missing cells, so no imputation was required.

The assignment column is `segment`:

| Arm | Rows |
|---|---:|
| No E-Mail | {{arm.no_email.n}} |
| Mens E-Mail | {{arm.mens.n}} |
| Womens E-Mail | {{arm.womens.n}} |

The outcomes are `visit` (binary), `conversion` (binary), and `spend` (nonnegative continuous). The pre-treatment covariates used for balance and secondary adjustment are `recency`, `history`, `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, and `channel`.

All {{audit.n_invariants}} audit invariants passed, with {{audit.n_invariants_failed}} failures. The invariants include binary outcome coding, nonnegative spend, conversion implying visit, spend being positive exactly when conversion equals one, arm membership, permitted covariate levels, recency range, positive history, and consistency between `history` and `history_segment`.

<!-- claim:C03 -->
The file contains {{audit.n_duplicate_excess}} excess exact-duplicate rows in {{audit.n_duplicate_groups}} duplicate groups, or {{audit.duplicate_share_pct}} of rows. The largest group contains 10 rows. Because there is no customer identifier, full-row equality cannot establish that two rows are the same person; the primary analysis therefore retains all rows and treats exact-duplicate exclusion only as a sensitivity.
<!-- /claim -->

Duplicate excess is not concentrated in one arm: the shares are {{dup.mens.share}} for Men's E-Mail, {{dup.womens.share}} for Women's E-Mail, and {{dup.no_email.share}} for No E-Mail. Similar duplicate rates across arms do not by themselves establish absence of bias.

Spend is zero for almost all rows, and the largest observed value is {{arm.no_email.spend_max}} in the No E-Mail arm. This zero-inflated distribution matters for the interpretation of the mean-spend estimand and for the frozen tail sensitivity, which is discussed below.

The file does not document the assignment mechanism, compliance, exposure, measurement window, sampling frame, or customer identity. The primary identification assumption is therefore that `segment` was randomly assigned. Balance is reported as a descriptive check, not as proof of randomization.
