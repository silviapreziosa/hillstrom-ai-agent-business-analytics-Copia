# Frozen analysis plan

**Project:** independent repeatability test — e-mail campaign effects on visits, conversions, spending
**Status:** FROZEN on approval (2026-11-18). Any deviation must be recorded in `decisions.md` and, if it
changes a reported result, in `mistakes.md`.
**Analyst model identifier:** `opencode/deepseek-v4.1-flash-free`
**Random seed:** `20261118` (all stochastic procedures)
**Input data:** `data/raw/hillstorm_no_indices.csv`
**Input SHA-256:** `00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0`
**Data file is read-only for this project. No row is ever written back.**

---

## 1. Research question

What are the effects of *assigning* customers to the Men's E-Mail or Women's E-Mail campaign, compared with
assigning them to No E-Mail, on (a) website visits, (b) conversions, (c) spending?

## 2. Estimand

Intention-to-treat (ITT) average effect of **assignment** to:

- C1: Men's E-Mail vs No E-Mail
- C2: Women's E-Mail vs No E-Mail
- C3 (secondary): Men's E-Mail vs Women's E-Mail

for the 64,000 customers in this experiment, over the observation window captured by the outcomes.

This is the effect of *being assigned to receive the e-mail*, not of opening, reading or acting on it.
No open/click data exist, so no per-protocol or treatment-on-the-treated effect can be identified.

## 3. Identification assumptions (stated explicitly)

1. **Random assignment.** The dataset is documented as a randomised e-mail experiment, but *the assignment
   mechanism cannot be established from the CSV alone*. This is an assumption, not a finding. It is
   supported only by (i) the documented provenance of the data and (ii) the observed balance of all 11
   baseline covariates across arms. If the assumption is wrong, every estimate below is an adjusted
   association, not a causal effect.
2. **SUTVA / no interference.** One customer's assignment does not affect another customer's outcome.
3. **No attrition / no missing outcomes.** All 64,000 rows have `visit`, `conversion`, `spend`. Verified in
   `scripts/00_audit.py`; reported as a count, not assumed.
4. **Outcome definitions are as named.** `visit` = website visit attributed to the campaign window,
   `conversion` = purchase, `spend` = dollars spent. These semantics are inferred from the column names and
   standard documentation of this dataset; they cannot be verified from the file.
5. **Consistency of exposure.** Assignment is the exposure; delivery failures are not observable and are
   part of the ITT estimand by construction.

Language policy: causal verbs ("assignment increased...") are used **only** under assumption 1, are scoped
to this customer population and window, and are never extended to opening/reading/engagement.

## 4. Outcomes and primary estimators

| Outcome | Scale | Estimand | Primary estimator |
|---|---|---|---|
| `visit` | binary | risk difference (percentage points) | OLS linear probability model, HC3 robust SE |
| `conversion` | binary | risk difference (percentage points) | OLS linear probability model, HC3 robust SE |
| `spend` | continuous, ≥0, 98.6% zeros | difference in mean $ per customer | OLS difference in means, HC3 robust SE |

- **Headline = unadjusted ITT** (design-based, no model dependence).
- 95% Wald CIs on the difference; per-arm Wilson score intervals in the appendix.
- 6 primary tests = 2 contrasts × 3 outcomes.

## 5. Pre-specified secondary / precision analyses

1. **ANCOVA**: same outcomes, adjusted for `recency`, `history`, `history_segment`, `mens`, `womens`,
   `newbie`, `zip_code`, `channel`, HC3 SEs. Reported alongside the headline. If a conclusion differs
   between unadjusted and adjusted, that disagreement is reported, not resolved by preference.
2. **Logit + average marginal effects** for `visit` and `conversion` (rare-event check on the LPM).
3. **Spend two-part decomposition**: Δmean = p₁·m₁ − p₀·m₀, split into the conversion-rate margin and the
   basket-size margin; both orderings of the sequential decomposition reported because the split is
   order-dependent.
4. **Head-to-head Men's vs Women's** (randomised contrast; secondary to the research question).
5. **Descriptive only, explicitly non-causal**: conversion rate conditional on `visit`, by arm.
   `visit` is post-treatment, so this is *not* a mediation analysis and will not be interpreted as one.

## 6. Multiplicity

Holm–Bonferroni across the 6 primary tests, family-wise error rate 5%. Raw and adjusted p-values both
reported. Heterogeneity tests use Benjamini–Hochberg FDR at 5% and are labelled exploratory.

## 7. Power (computed before estimation, 80% power, α = 0.05 two-sided)

| Outcome | MDE (absolute) | Note |
|---|---|---|
| visit | ≈ 0.84 pp | adequate |
| conversion | ≈ 0.20 pp | adequate in absolute terms, ~35% relative |
| spend | ≈ $0.32 / customer | **weakly powered**; a non-significant spend effect is not evidence of no effect |

## 8. Robustness and sensitivity (pre-specified)

- Permutation test on arm labels (design-based p-values, no distributional assumption).
- Non-parametric bootstrap percentile CIs for the spend differences (10,000 reps).
- Spend sensitivity: winsorise at the 99th percentile; drop the 12 observations at the $499 apparent cap.
- Unadjusted vs ANCOVA agreement.
- `history` continuous vs `history_segment` categorical (collinearity check).

## 9. Heterogeneity (exploratory, hypothesis-generating only)

Single pre-specified splits: `history_segment`, `channel`, `newbie`, `mens`, `womens`, `zip_code`, `recency`
group. Interaction terms, BH-FDR adjusted. No subgroup result may be promoted to a headline claim.

## 10. Business translation

- Incremental revenue per 100,000 customers targeted, with CI.
- Breakeven cost per e-mail sent (= incremental revenue per e-mail). Campaign cost is not in the data, so
  no ROI is computed and none will be claimed.
- Opportunity cost of sending the weaker campaign instead of the stronger one.

## 11. Verification (must be executed and inspected, not asserted)

1. Independent recomputation: a stdlib-only script (`scripts/05_verify.py`) re-derives every headline
   number from the raw CSV using closed-form formulas, and diffs against `results/*.csv` at 1e-9.
2. Internal consistency assertions: arm sizes, `conversion ⊆ visit`, `spend>0 ⇔ conversion`, mean-spend
   identity, CI brackets the point estimate, Holm monotonicity.
3. Permutation vs asymptotic p-value agreement on the 6 primary tests.
4. Determinism: rerun primary and spend scripts, compare output SHA-256.
5. Input hash pinned to the raw file.

Results of 1–5 are written to `results/05_verification.csv` and summarised in `report.md`. Any failure is
recorded in `mistakes.md` with cause, correction and retest outcome.

## 12. Reporting rules

- Every number in `report.md` is traceable to a file in `results/` and the script that produced it.
- Every filter/drop in any script prints `n_before -> n_after` and the reason.
- No row is dropped in the primary analysis.
- Missing data, outliers ($499 cap, spend skew) and sample sizes are reported explicitly.
