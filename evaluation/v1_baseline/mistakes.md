# Mistakes, corrections, deviations, and verification outcomes

Project: ITT effects of Men's / Women's E-Mail vs No E-Mail
Date: 2026-11-24
Raw data: `data/raw/hillstorm_no_indices.csv` (SHA-256 recorded in `logs/raw_sha256.txt`; never modified)

This file follows AGENTS.md rule 12. Each entry lists the error, how it was detected, the
cause, the correction, and the outcome of re-testing.

---

## M1 (major) — Control group accidentally pooled with the other treatment arm

**Detected during:** first run of `03_itt_main.py`, by comparing the unadjusted estimate with
the covariate-adjusted OLS estimate from `04_adjusted.py`. The two differed by ~2.5 pp on
visit (5.68 pp vs 8.24 pp), far more than sampling error under randomization.

**Error.** `welch_diff(y, treat)` was called with `treat = (df["arm"] == code)` on the full
dataset. Rows with `arm == 0` therefore included both No E-Mail and the other treatment arm.
The computed quantity was "code vs all other arms", not "code vs No E-Mail". For the M
contrast the reported control mean was 12.95% instead of 10.42%; for W it was 14.53% instead
of 10.42%.

**Cause.** The helper accepts a 0/1 treatment vector and has no knowledge of arm labels; the
calling scripts did not subset to the two relevant arms.

**Correction.**
- Added `arm_subset()` and `group_diff()` in `scripts/common.py`; `arm_subset` raises unless
  the code is M or W and returns only `{N, code}`.
- Rewrote `scripts/03_itt_main.py` and `scripts/02_balance.py` to use these helpers for every
  two-arm comparison.
- Added verification checks A3/A4 in `scripts/verify.py` that assert the control n equals the
  No E-Mail arm size (4,261) and is identical across contrasts.

**Re-test outcome.** Unadjusted and adjusted visit estimates now agree (8.214 pp vs 8.245 pp);
all primary, balance, secondary and sensitivity outputs were regenerated. `verify.py` reports
75/75 PASS, including A3/A4.

**Numbers affected before correction** (kept here for the audit trail, not for use):
M visit 5.68 pp, M conversion 0.42 pp, M spend $0.15; W visit 0.95 pp, W conversion 0.14 pp,
W spend $0.51. These are superseded by `results/03_itt_main.csv`.

**Lesson recorded.** Any two-arm contrast must be constructed from a two-arm subset, and the
control sample size must be asserted against the arm count.

---

## M2 — `TypeError: 'module' object is not callable` when fitting `spend ~ C(arm)`

**Detected during:** first run of `01_data_quality.py`.

**Cause.** `import common as C` shadowed patsy's `C()` function inside the formula namespace.

**Correction.** Renamed the module alias to `U` in every script; formulas now resolve to
patsy's `C()`.

**Re-test outcome.** `01_data_quality.py` completed; influence diagnostics written.

---

## M3 — `PatsyError: specified level 'No E-Mail' not found`

**Detected during:** first run of `04_adjusted.py`.

**Cause.** The regression uses the derived `arm` column coded `N/M/W`, so the reference level
must be `'N'`, not the label `'No E-Mail'`.

**Correction.** `C(arm, Treatment('N'))`; coefficient names `[T.M]` and `[T.W]`.

**Re-test outcome.** Adjusted models fit; estimates agree with the unadjusted ones within
0.08 pp / $0.004 after the M1 fix.

---

## M4 — `PatsyError: unrecognized token in constraint` for subgroup Wald tests

**Detected during:** first run of `06_secondary.py`.

**Cause.** `f_test()` constraint strings do not accept backtick-quoted coefficient names
containing `:`, `(`, `)`, `[` and `]`.

**Correction.** Build an explicit restriction matrix `R` selecting the interaction
coefficients and call `fit.wald_test(R, use_f=True, scalar=True)`.

**Re-test outcome.** All 8 interaction tests ran; no interaction survives BH-FDR 10%
(smallest BH p = 0.545 for visit x history_segment).

---

## M5 — Log-scale sensitivity rows flagged inconsistently

**Detected during:** first successful run of `05_sensitivity.py`; log1p rows showed
`consistent_with_primary = False` despite positive, significant estimates.

**Cause.** The sign comparison used `primary_estimate`, which is intentionally `NaN` for
log-scale rows; `sign(NaN) == sign(primary)` evaluated False.

**Correction.** Compare signs against a separate reference array taken from the primary file,
while keeping `delta_vs_primary` undefined for log-scale rows.

**Re-test outcome.** Log-scale rows now correctly report directional consistency; they remain
labelled as log-scale and are not interpreted as dollar effects.

---

## M6 (minor) — Leftover placeholder loop in `05_sensitivity.py`

**Detected during:** code review before execution.

**Correction.** Removed the unused loop that referenced `log1p_history` as if it were an
outcome. No results were produced by the placeholder.

---

## Deviations and decisions

### D1 (resolved by reviewer) — Pre-specified winsorization rule is degenerate

The approved plan specified winsorizing spend at the **pooled 99th percentile**. Because
99.02% of spend values are zero, that percentile is **$0**. Applying the rule literally sets
all spend to zero and forces every spend contrast to exactly 0 (reported in
`results/05_sensitivity.csv` as `winsor_p99_pooled`).

Action taken: the literal result is reported, and a clearly labelled **non-pre-specified
exploratory diagnostic** caps positive spend at the 99th percentile of positive spend
($347.81) (`winsor_p99_positive_DIAGNOSTIC`). Under that diagnostic variant the spend
estimates are essentially unchanged (M +$0.54, W +$0.78).

**Reviewer decision (2026-11-24).** The pre-specified pooled-99th-percentile winsorization is
retained unchanged as the approved sensitivity analysis and is explicitly reported as
degenerate and non-informative. The cap on positive spending at $347.81 remains a clearly
labelled, non-pre-specified exploratory diagnostic: it does not replace the approved
sensitivity analysis and is not used as confirmatory evidence. This decision changed no
primary estimand, estimate, standard error, p-value, confidence interval or inference method;
the affected numbers in `results/05_sensitivity.csv` are unchanged. Recorded also in
`report.md` Section 7.

### D2 — MDE figures differ from the planning note

`plan.md` quoted approximate MDEs from pooled outcome rates. `results/08_mde.csv` computes
them from control-arm moments and realized arm sizes: visit 2.30 pp, conversion 0.59 pp,
spend $0.61 at the Holm-adjusted alpha. This is a refinement of the planning calculation, not
a change to the analysis or to the decision rule. Both are documented.

### D3 — Normal-approximation inference

The plan specified HC3 robust standard errors and did not fix the reference distribution.
Inference uses the normal approximation (z), with Welch t p-values saved alongside
(`p_welch`) as a cross-check; they agree to four decimal places. Recorded as an analysis
choice in `plan.md` §11.

### D4 — Men's vs Women's E-Mail contrast

The 6-test primary family contains only the two email arms versus No E-Mail. M vs W is
reported as a secondary, exploratory contrast in `results/06_secondary.csv` and is not
multiplicity-controlled.

---

## Verification outcomes (executed, output inspected)

- `scripts/verify.py`: **75 checks, 75 PASS, 0 FAIL** (`results/verify_report.csv`).
  Checks cover arm counts, control-group definition (A3/A4), all six estimates, SEs, CIs,
  p-values, group means, Holm adjustment via an independent implementation
  (`statsmodels.stats.multitest`), Bonferroni simultaneous CIs, adjusted-model coefficients,
  logistic AME = LPM identity, de-duplicated estimates, observed max |SMD|, MDE formula, and
  CI/p structural sanity.
- Negative control: the suite includes a check (Z1) that a deliberate +0.01 perturbation of
  the first estimate is detected. It passes, so the comparison logic is not vacuous.
- Raw-file SHA-256 re-checked by `verify.py` (H0 PASS).
- `scripts/02_balance.py`: observed max |SMD| = 0.043652, permutation p = 0.7108
  (10,000 permutations). No covariate reaches |SMD| 0.10.
- `scripts/07_randomization.py`: 10,000 permutations; step-down max-t p-values agree with the
  Holm decisions.
- `scripts/05_sensitivity.py`: de-duplicated (11,975 rows), logistic AME, bootstrap BCa and
  statsmodels HC3 checks all agree with the primary conclusions; the literal winsorization
  check is degenerate as described in D1.
