# Decision log

Every analysis choice, in order, with the reason. Choices marked **PRE** were fixed in `plan.md` before any
estimation. Choices marked **POST** were forced by something discovered during execution and are flagged as
such; none of them changes a headline estimate.

---

## D01 — PRE — Estimand is ITT of assignment, not treatment-on-the-treated
Reason: the research question is phrased as "assigning customers to ...", and no open/click/delivery data
exist, so only assignment is observable. Per-protocol effects are not identified.

## D02 — PRE — Control arm is No E-Mail; two primary contrasts
Reason: matches the research question. Men's vs Women's is reported as a secondary randomised contrast.

## D03 — PRE — Randomisation is an assumption, not a verified property
Reason: the assignment mechanism cannot be established from the CSV. Balance of 11 baseline covariates
(max |SMD| = 0.0086) is supporting evidence, not proof. Stated in `plan.md` §3 and in the report.

## D04 — PRE — Linear probability model with HC3 is the headline for the two binary outcomes
Reason: the deliverable is a percentage-point effect that a marketer can act on. Odds ratios from a logit
are not directly interpretable as pp and are easily misread. With n≈21,300 per arm the LPM is well behaved;
logit average marginal effects are reported as a check, and Wilson intervals per arm are in the appendix.

## D05 — PRE — Difference in mean spend per customer is the headline spend estimand
Reason: it is the quantity that multiplies into revenue. Median/quantile and spend-among-converters analyses
are secondary because conditioning on conversion is conditioning on a post-treatment outcome.

## D06 — PRE — Two-part (hurdle) decomposition of the spend effect, both orderings reported
Reason: separates "more buyers" from "bigger baskets". The sequential split is order-dependent, so reporting
only one ordering would overstate precision of the attribution.

## D07 — PRE — Holm–Bonferroni over the 6 primary tests
Reason: controls FWER at 5% while being uniformly more powerful than Bonferroni; appropriate because
visit/conversion/spend are positively correlated within a contrast.

## D08 — PRE — Heterogeneity is exploratory with BH-FDR
Reason: 7 splits × 2 contrasts × 3 outcomes is a large search space with low power per cell; treating any of
it as confirmatory would be a false-discovery machine.

## D09 — PRE — Permutation inference as a design-based check
Reason: under random assignment the label-permutation test is valid for the sharp null without any outcome
model, so it independently checks the HC3 p-values.

## D10 — POST — Binary-outcome permutation p-values drawn from the hypergeometric distribution
Reason: for a binary outcome, the sum of outcomes in an arm under label permutation is exactly
hypergeometric(K, N, n_arm). Sampling that distribution is mathematically identical to permuting labels and
avoids 10^5 × 42,613-element shuffles. Spend is permuted explicitly (it is continuous). Both are recorded in
`results/01_primary.csv` / `results/05_verification.csv`. Equivalence was spot-checked against an explicit
label permutation on a 2,000-draw subsample (see `results/05_verification.csv`, row `perm_method_agreement`).

## D11 — POST — Spend permutation uses 20,000 draws, binary outcomes use 100,000
Reason: the continuous permutation requires materialising sampled subsets, so its cost is ~100× higher per
draw. 20,000 draws give a Monte-Carlo SE on a p-value near 0.05 of about 0.0015, which is ample for an
agreement check. MCSE is reported.

## D12 — PRE/POST — Exact duplicate records retained
Reason: 6,562 *excess* rows (7,634 rows sit in 1,072 duplicated groups, largest group 31 rows) are identical
on all 12 fields. With no customer ID and coarse covariates (8 of 12 fields binary or 3-level), exact
collisions are expected, and they are spread evenly across arms (12.04 / 11.75 / 11.99%). Dropping them would
arbitrarily delete real customers and perturb randomisation. Retained in all primary analyses; the count is
reported as a data-quality flag, and a deduplicated sensitivity analysis is reported so the reader can see
the impact.

## D16 — POST — Winsorisation point for the spend sensitivity is p95 among spenders ($362.20)
Reason: the spend distribution is 98.6% zeros, so a percentile of the *overall* distribution would be $0 and
winsorising would destroy the variable. p99 among spenders is $499 — the apparent cap itself — so it would be
a no-op. The first percentile with any bite is p95 among spenders = $362.20, which caps the top 29 spenders
(5% of 578) and is therefore a genuinely conservative stress test.

## D13 — PRE — `spend` treated as top-coded at $499
Reason: 12 observations sit exactly at 499.00, the maximum, which is the signature of a cap. Primary analysis
uses the data as given; sensitivity drops those 12 rows and winsorises at p99. Direction of any bias is
stated (understates spend effects if anything).

## D14 — PRE — No causal mediation analysis
Reason: `visit` is post-treatment. The conversion-given-visit table is descriptive and labelled as such.

## D15 — POST — Covariate `history_segment` used as a categorical, `history` continuous, never both in the
same primary model
Reason: `history_segment` is a binned version of `history`; including both creates near-collinearity. ANCOVA
uses `history` + `history_segment` only in the explicitly-flagged collinearity check, not in the headline
adjusted model. The headline adjusted model uses `history` (continuous) plus the other 9 covariates.

## D17 — POST — Normal-approximation Wald inference everywhere (CI and p on the same distribution)
Reason: the first run took CIs from a t(n−k) quantile but p-values from statsmodels' HC3 covariance, which
uses the normal distribution. Verification (V05) caught the mismatch: p-values differed in the 7th
significant figure. At df = 42,611 the difference is numerically irrelevant, but a CI and a p-value that
imply different reference distributions is a defect. Standardised on the normal approximation for every Wald
quantity (primary, ANCOVA, head-to-head, sensitivity), because HC3 inference is asymptotic anyway and the
normal reference is what the robust covariance matrix is built for. `df_resid` is still reported. Recorded as
`mistakes.md` M04.

## D18 — POST — Results are reported to 4 decimal places in the narrative
Reason: the underlying CSVs carry full precision; the narrative rounds for readability. Every rounded number
is a direct rounding of a value in `results/`, never an intermediate computation.

