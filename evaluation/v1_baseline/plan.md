# Analysis Plan — ITT effects of Men's / Women's E-Mail vs No E-Mail

Status: APPROVED (all four defaults). Implementation in Build mode.
Approved: 2026-11-24.

## 0. Scope and constraints

- Work exclusively inside this project directory.
- Never modify `data/raw/`.
- Log every filter, merge or drop with row counts and reasons.
- Every reported number must come from a file in `results/` and name the script that made it.
- Fix all random seeds. Log execution details.
- No causal claims beyond the ITT estimand.
- Record errors, corrections, deviations and verification outcomes in `mistakes.md`.

## 1. Data (inspected read-only at plan time)

`data/raw/hillstorm_no_indices.csv`, 12,799 rows x 12 columns.
Columns: `recency, history_segment, history, mens, womens, zip_code, newbie, channel,
segment, visit, conversion, spend`.

Verified at plan time:
- Arms: Mens 4,261; Womens 4,277; No E-Mail 4,261.
- No missing values.
- `conversion=1 => visit=1` (0 violations); `spend>0 <=> conversion=1` (0 violations);
  no negative spend.
- `history` inside its declared `history_segment` band for all rows; no zero history.
- `recency` integer 1..12.
- 824 fully duplicated rows; no customer ID, so duplicates may be distinct customers.
- Pooled descriptive scale: visit 14.8%, conversion 0.98%, spend mean 0.90, SD 11.72.
- The file is ~20% of the public 64,000-row experiment with the same 1:1:1 allocation,
  consistent with a random subsample; the subsampling rule cannot be verified. Limitation.

## 2. Primary estimands (ITT)

Assignment is treatment. Delivery/open is unobserved, so only ITT is identified.
Z in {M, W, N}; Y in {visit, conversion, spend}:

- ATE_M,Y = E[Y | Z=M] - E[Y | Z=N]
- ATE_W,Y = E[Y | Z=W] - E[Y | Z=N]

Spend primary = unconditional mean spend over all randomized customers (zeros included).
`spend | conversion` is secondary and non-causal (post-treatment selection).

Primary family: 2 arms x 3 outcomes = 6 contrasts.

## 3. Methods

Binary outcomes (visit, conversion): linear probability model, OLS with HC3 robust SE.
For a two-group comparison, the HC3 variance equals the Welch variance
`s1^2/n1 + s0^2/n0`; this identity is used in the independent verification.
Inference uses normal-approximation 95% CIs and two-sided z p-values (n is large).
Robustness: logistic regression with g-computation marginal effects; Fisher exact / Welch
t-test cross-checks.

Spend: OLS mean difference in dollars with HC3 robust SE (identical Welch variance formula).
Robustness: stratified percentile/BCa bootstrap (10,000 reps); winsorization at the pooled 99th
percentile; log1p-spend sensitivity on the log scale only; two-part decomposition
(visit, conversion|visit, spend|conversion) as descriptive mechanism.

Adjusted models (secondary precision check): `recency` (categorical, flexible),
`history_segment` (categorical), `mens`, `womens`, `zip_code`, `newbie`, `channel`.
`history` is a deterministic function of `history_segment`, so never both.

Assumptions: independent observations (no cluster ID; duplicates treated as distinct),
consistency/SUTVA, random assignment, no interference, positivity by randomization.

## 4. Multiplicity (approved default 1)

- Holm-Bonferroni across the 6 ITT contrasts, FWER 5%. Report raw p, Holm p, Bonferroni
  simultaneous 95% CIs, and unadjusted 95% CIs (labelled unadjusted).
- Cross-check: Westfall-Young step-down max-t, 10,000 permutations.
- Secondary families: Benjamini-Hochberg FDR 10% within each named family; exploratory only.

## 5. Approved defaults

1. Holm across all 6 ITT contrasts.
2. Unconditional mean spend primary; spend|conversion descriptive secondary.
3. Keep duplicates primary; de-duplicated sensitivity.
4. Unadjusted primary; adjusted robustness.

## 6. Data quality, balance, diagnostics

1. Integrity assertions (n=12,799, arm counts, no missing, conversion subset of visit,
   spend>0 iff conversion=1, recency range, history band). Failure halts.
2. Duplicate count and characterization.
3. Balance: per-covariate SMD vs No E-Mail, chi-square/Welch tests, permutation test on
   max |SMD| (10,000 permutations). Report imbalance; never drop covariates.
4. Outcome diagnostics: zero shares, skew, extrema; Cook's distance for the spend model.
5. Row accounting printed at every step.

## 7. Power / MDE (planning)

Two-sided, 80% power, ~4,261-4,277 per arm, pooled rates:
visit ~2.2 pp; conversion ~0.60 pp (~60% relative); spend ~$0.71.
At Holm alpha ~0.0083: visit ~2.7 pp, conversion ~0.74 pp, spend ~$0.88.
Conversion is underpowered; null = "no evidence of a detectable effect".

## 8. Verification

1. SHA-256 of raw CSV, package versions, platform, seeds in `logs/run_log.md`.
2. `scripts/verify.py`: independent recomputation via different code path
   (manual formulas + `scipy.stats.ttest_ind`), comparison at 1e-8 (estimates/SE/CI) and
   1e-6 (p-values); prints PASS/FAIL per number. Results inspected before any claim.
3. Derivation audit: `data/processed/analysis.csv`, `data/processed/data_derivation_log.csv`.
4. Report numbers generated from `results/*.csv`; no hand-typed estimates.
5. Sensitivity matrix: unadjusted vs adjusted; all vs de-duplicated; raw vs winsorized spend;
   analytic vs permutation p; LPM vs logistic marginal effects.
6. `mistakes.md` for any error, cause, correction, re-test.
7. Sanity checks: arm counts sum to 12,799; pooled outcome means reproduce.

## 9. Outputs

```
scripts/01_data_quality.py   -> results/01_data_quality.csv
scripts/02_balance.py        -> results/02_balance.csv, figures/balance_smd.png
scripts/03_itt_main.py       -> results/03_itt_main.csv
scripts/04_adjusted.py       -> results/04_itt_adjusted.csv
scripts/05_sensitivity.py    -> results/05_sensitivity.csv
scripts/06_secondary.py      -> results/06_secondary.csv
scripts/07_randomization.py  -> results/07_rand_inference.csv
scripts/08_power.py          -> results/08_mde.csv
scripts/verify.py            -> results/verify_report.csv
data/processed/analysis.csv, data/processed/data_derivation_log.csv
logs/run_log.md, logs/model_calls.md
plan.md, mistakes.md, report.md
```

## 10. Limitations

- ITT only, not the effect of receiving or reading e-mail.
- Conversion is rare; low power; null is not evidence of no effect.
- No customer ID; duplicate handling ambiguous; independence assumed; no clustering.
- File is ~20% of the known experiment; subsampling rule unverifiable.
- Covariates cannot address unobserved confounding, but randomization makes them unnecessary
  for identification; adjusted models are precision checks.
- Many outcomes/subgroups raise false-positive risk; Holm/max-t and FDR bound it, but
  exploratory findings remain hypothesis-generating.
- Spend is zero-inflated and heavy-tailed; mean differences sensitive to extreme converters,
  hence winsorized and bootstrap checks.

## 11. Analysis choices log

- Inference uses normal approximation (z) because n per arm > 4,200; Welch t p-values are
  produced as a cross-check.
- `recency` entered as categorical in adjusted models to avoid imposing linearity.
- Winsorization threshold computed pooled, not by arm, to avoid arm-specific outcome peeking.
- Bootstrap is stratified by arm so arm sizes are preserved.
- Duplicates retained in primary because there is no customer ID; a de-duplicated sensitivity
  run is reported.
