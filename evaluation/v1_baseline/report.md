# Intention-to-treat effects of Men's and Women's E-Mail assignment

**Research question.** Estimate the ITT effects of assignment to Men's E-Mail and
Women's E-Mail versus No E-Mail on visits, conversions, and mean spending; assess data
quality, baseline balance, uncertainty, robustness, and the limits of causal interpretation.

**Data.** `data/raw/hillstorm_no_indices.csv` (12,799 rows), SHA-256 recorded in
`logs/raw_sha256.txt`. The file was never modified.

**Design.** Randomized three-arm experiment; assignment (not delivery) is observed.
All effects below are ITT effects of assignment. No delivery/open data exist, so these
are not effects of receiving or reading an e-mail.

## 1. Headline results

All six pre-specified ITT contrasts, with Holm-Bonferroni adjustment across the family.

| Contrast | Outcome | Estimate | Unadjusted 95% CI | p (raw) | p (Holm) | Simultaneous 95% CI |
|---|---|---|---|---|---|---|
| M vs N | visit | +8.21 pp | [+6.73, +9.70] pp | 2.43e-27 | 1.46e-26 | [+6.21, +10.21] |
| M vs N | conversion | +0.66 pp | [+0.25, +1.07] pp | 0.0017 | 0.0066 | [+0.11, +1.21] |
| M vs N | spend | +0.53 USD | [+0.12, +0.95] USD | 0.0124 | 0.0247 | [-0.03, +1.10] |
| W vs N | visit | +5.06 pp | [+3.64, +6.48] pp | 2.94e-12 | 1.47e-11 | [+3.15, +6.97] |
| W vs N | conversion | +0.47 pp | [+0.08, +0.85] pp | 0.0186 | 0.0247 | [-0.06, +0.99] |
| W vs N | spend | +0.77 USD | [+0.27, +1.28] USD | 0.0027 | 0.0080 | [+0.09, +1.45] |

Source: `results/03_itt_main.csv` (`scripts/03_itt_main.py`). Simultaneous intervals
use the conservative Bonferroni multiplier z = 2.394; Holm step-down p-values are less
conservative, which is why two contrasts (M spend, W conversion) have Holm p < 0.05
while their Bonferroni simultaneous intervals touch zero. Both are valid; the Holm
decision is the pre-specified one.

Reading the magnitudes (control means from `results/03_itt_main.csv`):

- **Men's E-Mail:** visit rate 18.63% vs 10.42% in control (+8.21 pp, a 79% relative increase); conversion 1.27% vs 0.61% (+0.66 pp); mean spend $1.00 vs $0.47 per randomized customer (+0.53 USD).
- **Women's E-Mail:** visit rate 15.48% vs 10.42% in control (+5.06 pp, a 49% relative increase); conversion 1.08% vs 0.61% (+0.47 pp); mean spend $1.24 vs $0.47 per randomized customer (+0.77 USD).

## 2. Data quality

- 14 integrity checks, 0 failures (`results/01_data_quality.csv`).
- No missing values; `conversion=1` always implies `visit=1`; positive spend occurs if
  and only if `conversion=1`; no negative spend; `history` lies in its declared band for
  every row; `recency` is 1–12.
- 824 exact duplicate rows (1,234 rows in duplicate groups). There is no customer ID, so
  these may be distinct customers with identical covariates. They are retained in the
  primary analysis and removed in a sensitivity analysis.
- Spend is extremely zero-inflated (99.02% zeros).

| Outcome | Mean | SD | Min | Max | Zero share |
|---|---|---|---|---|---|
| visit | 0.1484 | 0.3556 | 0.00 | 1.00 | 0.8516 |
| conversion | 0.0098 | 0.0987 | 0.00 | 1.00 | 0.9902 |
| spend | 0.9038 | 11.7158 | 0.00 | 384.83 | 0.9902 |

Spend influence diagnostics: max Cook's distance 0.0843; 126 rows exceed 4/n (these are converters, not data errors); no observation was removed. Source: `results/01_spend_influence.csv`.

## 3. Baseline balance

Maximum absolute standardized mean difference across all covariates and both contrasts: **0.0437**; permutation p-value for the maximum = **0.7108** (10,000 label permutations, seed 20261124). 0 covariate-level comparisons exceed the |SMD| = 0.10 threshold (`results/02_balance.csv`).

The only covariate with a raw p-value below 0.05 is `newbie` (M vs N, SMD 0.0437,
p = 0.046). This is consistent with chance given the number of comparisons; adjusted
and unadjusted estimates agree closely (Section 4), so the conclusion does not depend on it.

## 4. Covariate-adjusted estimates (precision check)

| Contrast | Outcome | Adjusted estimate | HC3 95% CI | p (Holm) | Unadjusted estimate |
|---|---|---|---|---|---|
| M vs N | conversion | +0.66 pp | [+0.25, +1.07] pp | 0.0064 | +0.66 pp |
| M vs N | spend | +0.54 USD | [+0.11, +0.96] USD | 0.0254 | +0.53 USD |
| M vs N | visit | +8.24 pp | [+6.78, +9.71] pp | 1.60e-27 | +8.21 pp |
| W vs N | conversion | +0.47 pp | [+0.08, +0.86] pp | 0.0254 | +0.47 pp |
| W vs N | spend | +0.78 USD | [+0.27, +1.28] USD | 0.0074 | +0.77 USD |
| W vs N | visit | +5.14 pp | [+3.74, +6.54] pp | 3.24e-12 | +5.06 pp |

Source: `results/04_itt_adjusted.csv` (`scripts/04_adjusted.py`). Adjustment uses
`recency` (categorical), `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, `channel`.
The largest change versus the unadjusted estimate is 0.08 on the reported scale, i.e. adjustment is a precision check, not a different answer.

## 5. Randomization inference and multiplicity

| Contrast | Outcome | Permutation p | Max-t single-step p | Max-t step-down p | Holm p |
|---|---|---|---|---|---|
| M vs N | visit | 1.00e-04 | 1.00e-04 | 1.00e-04 | 1.46e-26 |
| M vs N | conversion | 0.0012 | 0.0068 | 0.0040 | 0.0066 |
| M vs N | spend | 0.0108 | 0.0551 | 0.0212 | 0.0247 |
| W vs N | visit | 1.00e-04 | 1.00e-04 | 1.00e-04 | 1.47e-11 |
| W vs N | conversion | 0.0184 | 0.0841 | 0.0212 | 0.0247 |
| W vs N | spend | 0.0018 | 0.0107 | 0.0054 | 0.0080 |

Source: `results/07_rand_inference.csv` (`scripts/07_randomization.py`), 10,000
permutations, seed 20261124. The step-down max-t procedure controls the family-wise
error rate without the normal approximation and agrees with the Holm decisions. The
single-step max-t is more conservative; it is reported for transparency, not as the
primary decision rule.

## 6. Secondary and exploratory analyses

- **Men's vs Women's E-Mail (visit):** +3.16 pp ([+1.56, +4.75] pp, p = 0.0001). This contrast is
  outside the pre-specified 6-test family and is exploratory.

- **M vs N, conditional quantities (descriptive):** conversion among visitors +0.95 pp ([-1.86, +3.75] pp, n = 1238 visitors); spend among converters +2.39 USD ([-29.78, +34.55] USD, n = 80 converters).
- **W vs N, conditional quantities (descriptive):** conversion among visitors +1.09 pp ([-1.83, +4.01] pp, n = 1106 visitors); spend among converters +38.62 USD ([+1.98, +75.26] USD, n = 72 converters).

  These condition on post-treatment variables and are not ITT effects. The
  `spend|conversion` comparison rests on very few converters and is fragile; its
  p-value is not multiplicity-controlled.

**Subgroup interactions** (arm x covariate, Wald tests with HC3, 8 tests):
the smallest BH-adjusted p-value is 0.545; no interaction survives FDR 10%.

## 7. Sensitivity analyses

| Check | Result | Consistent with primary? |
|---|---|---|
| De-duplicated sample (11,975 rows) | All 6 estimates move by < 0.32 pp / < $0.05 | Yes (6/6) |
| Logistic AME for visit/conversion | Identical to LPM (saturated model) | Yes (4/4) |
| Stratified BCa bootstrap (spend) | CIs close to analytic | Yes (2/2) |
| statsmodels HC3 cross-check | SEs agree to < 0.0001 | Yes (6/6) |
| log1p(spend) | Positive on log scale | Directionally yes; not a dollar effect |
| Winsorize spend at pooled p99 | Degenerate: pooled p99 = $0, effect becomes 0 | **Not usable** |
| Winsorize positive spend at p99(+) = $347.81 (exploratory diagnostic, not pre-specified) | M +$0.54, W +$0.78 | Directionally yes; not confirmatory |

The literal pre-specified winsorization rule is degenerate because 99.02% of spend
values are zero, so the pooled 99th percentile is zero. Both the literal result and the
positive-spend cap are saved in `results/05_sensitivity.csv` (`scripts/05_sensitivity.py`).

**Reviewer decision (2026-11-24):** the pre-specified pooled-99th-percentile rule is
retained unchanged as the approved sensitivity analysis and is reported as degenerate and
non-informative. The $347.81 cap on positive spend remains a clearly labelled,
non-pre-specified exploratory diagnostic: it does not replace the approved sensitivity
analysis and is not used as confirmatory evidence. No primary estimand, estimate,
standard error, p-value, confidence interval or inference method was changed by this
decision.

## 8. Power and minimum detectable effects

| Contrast | Outcome | MDE at Holm alpha | Relative to control mean | Realized CI half-width |
|---|---|---|---|---|
| M vs N | visit | 2.30 pp | 22% | 1.49 pp |
| M vs N | conversion | 0.59 pp | 96% | 0.41 pp |
| M vs N | spend | 0.61 USD | 130% | 0.42 USD |
| W vs N | visit | 2.30 pp | 22% | 1.42 pp |
| W vs N | conversion | 0.59 pp | 96% | 0.39 pp |
| W vs N | spend | 0.61 USD | 130% | 0.50 USD |

Source: `results/08_mde.csv` (`scripts/08_power.py`), two-sided, 80% power, based on
control-arm moments and realized arm sizes. Conversion can only detect a roughly
doubling of the control rate at the Holm-adjusted level; the conversion results are
therefore less precise than the visit and spend results, and a null would not have
meant "no effect".

## 9. Verification

- Independent recomputation: **75/75 checks PASS, 0 FAIL**
  (`results/verify_report.csv`, `scripts/verify.py`). The raw CSV is re-read and the
  six estimates, SEs, CIs, p-values and group means are recomputed with a different
  code path (`scipy.stats.ttest_ind`, manual formulas) and compared at 1e-8/1e-9.
- Checks A3/A4 specifically assert that the control group is the No E-Mail arm only,
  guarding the pooled-control error documented in `mistakes.md`.
- The verification suite includes a negative-control row that confirms a deliberate
  0.01 perturbation is detected.
- Raw-file SHA-256 is recorded before the run and re-checked by `verify.py`.

## 10. Limitations

- **ITT only.** Assignment is randomized; delivery, opening and reading are not observed.
  These estimates are not the effect of receiving or reading an e-mail.
- **Conversion is rare (0.98%).** Power is low; confidence intervals are wide on the
  relative scale. A non-significant conversion result would not establish no effect.
- **No customer ID.** Duplicate rows cannot be distinguished from distinct customers;
  independence is assumed and no clustering is possible. De-duplication does not change
  the conclusions.
- **The file is ~20% of the known 64,000-row experiment.** It is consistent with a random
  subsample, but the subsampling rule cannot be verified from the file. If subsampling
  depended on outcomes, ITT would be biased; nothing in the file allows us to check this.
- **Spend is zero-inflated and heavy-tailed.** Mean differences are sensitive to a few
  large converters; bootstrap and winsorized checks are reported. The pre-specified
  winsorization rule was degenerate and is reported as non-informative; the positive-spend
  cap is an exploratory diagnostic only.
- **Multiple outcomes and subgroups.** Holm/max-t controls the 6-test family; secondary
  and subgroup results are exploratory and not confirmatory.
- **Covariate adjustment** cannot fix unobserved confounding, but randomization makes
  adjustment unnecessary for identification; adjusted estimates are precision checks.

## 11. Files

| Path | Content |
|---|---|
| `plan.md` | Approved plan and analysis choices |
| `results/01_data_quality.csv` | 14 integrity checks and duplicate diagnostics |
| `results/01_outcome_descriptives.csv` | Pooled outcome distributions |
| `results/01_spend_influence.csv` | Cook's distance / leverage diagnostics |
| `results/02_balance.csv`, `figures/balance_smd.png` | Balance and max-SMD permutation test |
| `results/03_itt_main.csv` | Six primary ITT estimates |
| `results/04_itt_adjusted.csv` | Covariate-adjusted estimates |
| `results/05_sensitivity.csv` | De-duplication, bootstrap, logistic AME, winsorization |
| `results/06_secondary.csv` | M vs W, conditional quantities, subgroup interactions |
| `results/07_rand_inference.csv` | Permutation and max-t multiplicity results |
| `results/08_mde.csv` | Minimum detectable effects |
| `results/verify_report.csv` | Independent verification, PASS/FAIL |
| `data/processed/analysis.csv` | Analysis dataset (raw columns + derived) |
| `logs/run_log.md`, `logs/execution_log.txt` | Environment, hash, seeds, timings, stdout |
| `mistakes.md` | Errors, corrections, deviations, verification outcomes |

Reproduce with `python3 scripts/run_all.py`. All scripts are deterministic given the
seed 20261124; the only stochastic steps are the bootstrap and permutation tests.
