# Effects of Men's E-Mail and Women's E-Mail campaigns on visits, conversions and spending

**Independent repeatability test — final report**

| | |
|---|---|
| Date | 2026-11-18 |
| Data | `data/raw/hillstorm_no_indices.csv` (64,000 rows × 12 columns, SHA-256 `00a6a868…a2c0`) |
| Design | 3-arm randomised e-mail experiment, 1/3 per arm |
| Estimand | intention-to-treat effect of *assignment* |
| Analyst model | `opencode/deepseek-v4.1-flash-free` (no LLM call produced any number) |
| Seed | 20261118 |
| Frozen plan | `plan.md` · choices `decisions.md` · errors `mistakes.md` · environment `logs/environment.txt` |
| Verification | **163 / 163 checks passed** (`results/05_verification.csv`) |

---

## 1. Answer in brief

Assignment to either campaign raised all three outcomes relative to No E-Mail, and every one of the six
pre-specified tests survives Holm correction. The Men's campaign is about 1.7× as effective as the Women's
campaign on visits, 2.2× on conversions and 1.8× on revenue per customer. The entire spending gain comes
from **more customers buying**, not from larger baskets.

| | Visits | Conversions | Spend per customer |
|---|---|---|---|
| **Men's vs No E-Mail** | **+7.66 pp** | **+0.68 pp** | **+$0.770** |
| **Women's vs No E-Mail** | **+4.52 pp** | **+0.31 pp** | **+$0.424** |

Under random assignment these are causal effects of *being assigned* the e-mail, for this customer
population and this campaign window. See §3 for the assumption that this rests on, and §12 for what cannot
be concluded.

---

## 2. Data and data quality

Audited in `scripts/00_audit.py` → `results/00_quality_checks.csv` (20 checks, all passed).

| Check | Result |
|---|---|
| Rows / columns | 64,000 / 12 — matches the documented experiment size |
| Missing cells | **0** in all 12 columns |
| Arm sizes | Men's 21,307 · Women's 21,387 · No E-Mail 21,306 (equal-allocation χ² p = 0.90) |
| `conversion=1` without `visit=1` | 0 rows |
| `spend>0` without `conversion=1` | 0 rows |
| `conversion=1` with `spend=0` | 0 rows |
| `visit>0` without conversion | 8,816 rows (browsing without purchase — expected) |
| `history_segment` vs `history` | 0 rows outside their labelled bin |
| Exact duplicate records | 6,562 excess rows across 1,072 groups (7,634 rows implicated) — see §2.1 |
| `spend` top-coding | 12 rows at exactly $499.00 (the maximum) — see §12 |

Descriptive outcome levels (`results/00_descriptives.csv`, `scripts/00_audit.py`):

| Arm | n | Visits | Conversion | Spenders | Mean spend | Total spend |
|---|---|---|---|---|---|---|
| Men's E-Mail | 21,307 | 3,894 (18.28%) | 267 (1.253%) | 267 | $1.4226 | $30,311.69 |
| Women's E-Mail | 21,387 | 3,238 (15.14%) | 189 (0.884%) | 189 | $1.0772 | $23,038.11 |
| No E-Mail | 21,306 | 2,262 (10.62%) | 122 (0.573%) | 122 | $0.6528 | $13,908.33 |

### 2.1 The duplicate records are outcome-dependent — this matters

6,562 rows repeat an earlier record exactly. With no customer ID and 8 of 12 fields binary or 3-level,
some collisions are expected; they are spread evenly across arms (11.75% / 12.04% / 11.99% of each arm), so
they cannot bias the randomisation.

But they are **not** outcome-neutral: among the 7,634 rows inside duplicated groups there are
**0 conversions and 0 spenders**, and their visit rate is 8.15% versus 15.56% outside
(`results/00_duplicate_outcomes.csv`). That is structural, not chance: an exact duplicate must also match on
`spend`, which is $0 for 98.6% of customers, so only zero-spend rows collide.

**Consequence:** de-duplicating is a selection on the outcome, not neutral cleaning. Duplicates are therefore
**retained** in the primary analysis (`decisions.md` D12), and the deduplicated variant is reported as a
sensitivity analysis only (§8), where it inflates the conversion and spend estimates by ~11%.

### 2.2 Treatment comparability

All 11 baseline covariates are balanced (`results/00_balance_smd.csv`): **max |SMD| = 0.0116** across 36
covariate-level comparisons, far below the conventional 0.10 threshold, with no single comparison above 0.05.
Categorical covariates are independent of arm (χ² p-values 0.36–0.93).

---

## 3. Identification: the assumption this analysis rests on

**The assignment mechanism cannot be established from the CSV alone.** The dataset is documented as a
randomised e-mail experiment, and the observed balance is consistent with that, but balance is evidence, not
proof: a confounded allocation could also produce balanced covariates.

The analysis therefore assumes:

1. **Random assignment** to the three arms (external design claim; not verifiable here).
2. **No interference** between customers (SUTVA).
3. **No attrition** — verified: every one of the 64,000 customers has all three outcomes.
4. **Outcome definitions as named** — `visit`, `conversion`, `spend` over the campaign window. These
   semantics are inferred from the column names and the dataset's standard documentation; they cannot be
   verified from the file.

If assumption 1 is wrong, every estimate below degrades from "assignment increased X" to "assignment was
associated with X". Nothing else in the analysis changes.

Causal language is used **only** for assignment effects. No claim is made about opening, reading, or
engagement, because no delivery/open/click data exist.

---

## 4. Method

Full detail in `plan.md` §4–§9. In brief:

- Two contrasts (Men's vs No E-Mail, Women's vs No E-Mail) × three outcomes, **unadjusted ITT** as the
  headline: OLS linear probability / mean model with **HC3** heteroskedasticity-robust SE, normal-approximation
  95% CI.
- **Pre-specified ANCOVA** on 10 baseline covariates (`history` continuous, `history_segment` excluded to
  avoid collinearity — `decisions.md` D15) as a precision check; both reported, neither substituted.
- **Holm–Bonferroni** across the 6 primary tests, FWER 5%, raw and adjusted p both reported.
- **Permutation inference** (design-based, no outcome model) as an independent check.
- **Logit average marginal effects** for the two binary outcomes, since conversion is rare (0.57%).
- Methods were fixed in `plan.md` before estimation. Deviations are logged in `decisions.md` (D10, D11, D15,
  D16, D17) and none changed an estimate's sign, size or significance.

**Pre-analysis power** (`results/01_power_mde.csv`): MDE at 80% power is 0.95/0.91 pp for visits,
0.26/0.23 pp for conversion and $0.41/$0.37 per customer for spend. Spending is the weakly powered outcome;
a non-significant spend result would not have been evidence of no effect.

---

## 5. Primary results — all six estimates

Unadjusted ITT, HC3 robust SE, normal-approximation 95% CI. Source: `results/01_primary.csv`
(`scripts/01_primary.py`).

| Contrast | Outcome | Estimate | 95% CI | Raw p | Holm p | Relative lift |
|---|---|---|---|---|---|---|
| Men's vs No E-Mail | Visit (pp) | **+7.6590** | [+6.9953, +8.3226] | 2.77e-113 | 1.66e-112 | +72.1% [65.9, 78.4] |
| Men's vs No E-Mail | Conversion (pp) | **+0.6805** | [+0.5000, +0.8610] | 1.47e-13 | 5.89e-13 | +118.8% [87.3, 150.4] |
| Men's vs No E-Mail | Spend ($/cust) | **+0.7698** | [+0.4851, +1.0545] | 1.16e-07 | 3.47e-07 | +117.9% [74.3, 161.5] |
| Women's vs No E-Mail | Visit (pp) | **+4.5233** | [+3.8894, +5.1573] | 1.94e-44 | 9.70e-44 | +42.6% [36.6, 48.6] |
| Women's vs No E-Mail | Conversion (pp) | **+0.3111** | [+0.1499, +0.4724] | 1.56e-04 | 3.12e-04 | +54.3% [26.2, 82.5] |
| Women's vs No E-Mail | Spend ($/cust) | **+0.4244** | [+0.1690, +0.6799] | 1.13e-03 | 1.13e-03 | +65.0% [25.9, 104.1] |

Reading the table: the control (No E-Mail) rates are 10.62% visit, 0.573% conversion and $0.6528 spend per
customer (`results/00_descriptives.csv`). Relative lift divides the absolute effect by the control mean; the
relative CI treats the control mean as fixed and is therefore approximate.

- All six effects are positive and significant at 5% after Holm correction. **No result depends on the
  multiplicity adjustment**: even the weakest (Women's spend, raw p = 1.13e-03) survives unadjusted and
  adjusted, and Holm cannot change it because it is the largest p-value in the family.
- Per-arm rates with Wilson intervals: `results/01_wilson.csv`.

### 5.1 The permutation check agrees

Design-based permutation p-values (`results/01_permutation.csv`), which assume nothing about the outcome
distribution: 1.0e-05 (the Monte Carlo floor, 1/(100,000+1)) for Men's visits, Men's conversions and Women's
visits; 5.0e-05 for Men's spend; 2.4e-04 for Women's conversions; 8.5e-04 for Women's spend. Every
design-based p is consistent with its asymptotic counterpart; nothing is an artefact of the HC3
approximation.

### 5.2 The adjusted estimates agree with the headline

`results/01_primary.csv` columns `est_adj` / `ci_lo_adj` / `ci_hi_adj` / `p_adj_raw`:

| Contrast | Outcome | Unadjusted | ANCOVA | Change |
|---|---|---|---|---|
| Men's | Visit pp | +7.6590 | +7.6059 [+6.9518, +8.2600] | −0.7% |
| Men's | Conversion pp | +0.6805 | +0.6773 [+0.4971, +0.8576] | −0.5% |
| Men's | Spend $ | +0.7698 | +0.7669 [+0.4825, +1.0512] | −0.4% |
| Women's | Visit pp | +4.5233 | +4.5409 [+3.9153, +5.1665] | +0.4% |
| Women's | Conversion pp | +0.3111 | +0.3112 [+0.1501, +0.4723] | +0.0% |
| Women's | Spend $ | +0.4244 | +0.4246 [+0.1694, +0.6799] | +0.1% |

Maximum relative difference between the two estimators is 0.69%, well inside the pre-registered 5% agreement
tolerance. Randomisation makes the unadjusted estimate unbiased; adjustment only removes residual noise, and
here there was almost no noise to remove.

### 5.3 Logistic check on the rare-event concern

`results/01_logit_ame.csv`: average marginal effects are +7.66 pp (visit) and +0.709 pp (conversion) for
Men's, +4.56 pp and +0.317 pp for Women's — within 0.05 pp of the LPM. Odds ratios are 1.91 / 2.20 (Men's) and
1.52 / 1.55 (Women's); they look far larger than the pp effects only because the base rate is near zero,
which is exactly why the LPM is the headline.

---

## 6. Head-to-head: Men's vs Women's

Secondary, randomised, **not** in the Holm family (`results/01_headtohead.csv`):

| Outcome | Women's − Men's | 95% CI | p |
|---|---|---|---|
| Visit (pp) | −3.1356 | [−3.8428, −2.4285] | 3.61e-18 |
| Conversion (pp) | −0.3694 | [−0.5644, −0.1743] | 2.06e-04 |
| Spend ($/customer) | −0.3454 | [−0.6583, −0.0326] | 3.05e-02 |

Sending the Women's e-mail instead of the Men's e-mail costs visits and orders by a wide margin. The spend
difference is the weakest of the three: p = 0.030 **would not survive a Bonferroni correction across these
three tests (0.091)**. Treat the revenue gap as likely but not firmly established; treat the visit and
conversion gaps as established.

---

## 7. Where the spending gain comes from

Two-part decomposition of Δmean spend = p₁·m₁ − p₀·m₀, where p = conversion rate and m = mean spend among
converters (`results/02_two_part.csv`, `results/02_bootstrap.csv`, `scripts/02_spend.py`):

| | Conversion rate | Mean spend among converters | Total Δ |
|---|---|---|---|
| Control | 0.573% | $114.00 | — |
| Men's | 1.253% | $113.53 | +$0.7698 |
| Women's | 0.884% | $121.89 | +$0.4244 |

| Contrast | Conversion margin | Basket margin | Conversion share |
|---|---|---|---|
| Men's (ordering A) | +$0.7726 [+0.5485, +1.0065] | −$0.0027 [−$0.1356, +$0.1271] | **100.4%** |
| Women's (ordering A) | +$0.3792 [+0.1824, +$0.5908] | +$0.0452 [−$0.0884, +$0.1806] | **89.4%** |

Basket-size difference among converters: Men's −$0.51 [−$23.78, +$22.34], Women's +$7.76 [−$15.87, +$31.28]
— both indistinguishable from zero. Both orderings of the sequential decomposition are in the CSV because the
split is order-dependent; the residual is 0.00e+00 in every case, as it must be.

**Business reading:** the campaigns buy *more buyers*, not *bigger baskets*. There is no evidence of a
quality-upgrade effect on order value. The spend gain is therefore a volume story and scales with reach.

---

## 8. Robustness and sensitivity

All from `results/02_sensitivity.csv` (`scripts/02_spend.py`); percentages are change in the estimate versus
the baseline.

| Variant | Rows | Men's spend | Women's spend |
|---|---|---|---|
| Baseline | 64,000 | $0.7698 (p=1.16e-07) | $0.4244 (p=1.13e-03) |
| Winsorised at p95 among spenders ($362.20) | 64,000, 28 values capped | $0.7374 (−4.2%, p=3.9e-08) | $0.4135 (−2.6%, p=6.6e-04) |
| Drop the 12 rows at $499.00 | 63,988 (12 dropped) | $0.6765 (−12.1%, p=1.7e-07) | $0.3781 (−10.9%, p=1.3e-03) |
| De-duplicated (keep first) | 57,438 (6,562 dropped) | $0.8512 (+10.6%, p=1.4e-07) | $0.4726 (+11.4%, p=1.2e-03) |

- **Tail dependence:** the $499 cap matters. Removing 12 observations (0.02% of the data) cuts the spend
  estimate by 11–12%. The cap biases the estimate *downward*, so the headline is conservative, but the
  precision implied by the CI is somewhat optimistic.
- **Deduplication** raises conversion and spend by ~11% *mechanically*: the dropped rows contain zero
  conversions and zero spenders, so removing them inflates every rate. It does not make deduplication the
  better analysis — it shows the opposite (§2.1).
- Direction, significance and ordering of the two campaigns are unchanged in every variant.
- **Collinearity check:** replacing continuous `history` with categorical `history_segment` moves the adjusted
  spend coefficient from $0.7669 to $0.7653 (Men's) and from $0.4246 to $0.4254 (Women's) — negligible.
- **Bootstrap vs analytical spend CI:** Men's [+$0.4835, +$1.0575] vs [+$0.4851, +$1.0545]; Women's
  [+$0.1678, +$0.6801] vs [+$0.1690, +$0.6799]. The normal approximation is not distorting spend inference.

---

## 9. Who responds (exploratory — not confirmatory)

42 interaction tests across 7 pre-specified splits, Benjamini–Hochberg FDR 5%
(`results/03_interaction_tests.csv`). **Two survive**: the Women's campaign's effect on visits varies with
prior purchase history of women's merchandise (p = 3.0e-22, BH 1.3e-20) and, inversely, with men's merchandise
history (p = 1.0e-15, BH 2.2e-14).

| Split | Women's e-mail, visit effect | Men's e-mail, visit effect |
|---|---|---|
| Previously bought women's merch (n=23,433) | **+7.31 pp** [+6.41, +8.22] | +8.26 pp [+7.34, +9.17] |
| No women's merch history (n=19,260) | **+1.11 pp** [+0.24, +1.97] | +6.92 pp [+5.95, +7.88] |
| Previously bought men's merch (n=23,527) | +2.18 pp [+1.33, +3.02] | +8.16 pp [+7.24, +9.08] |
| No men's merch history (n=19,166) | +7.40 pp [+6.44, +8.35] | +7.06 pp [+6.11, +8.01] |

Same pattern for conversion: Women's e-mail lifts conversion by +0.514 pp [+0.279, +0.748] among prior
women's-merchandise buyers versus +0.063 pp [−0.152, +0.278] among non-buyers (BH-adjusted interaction
p = 0.077, so this one is *not* FDR-significant).

**Interpretation, with required caution:** the Women's campaign is close to useless for customers with no
women's-merchandise history and strong for those with one; the Men's campaign works broadly and is *not*
strongly moderated. That is a plausible relevance/attention mechanism and is the most commercially useful
finding after the headline. It is still exploratory: the study was not powered or pre-registered for
subgroups, 42 tests were run, and the conversion interaction does not clear FDR. A confirmation experiment
targeting the split is needed before acting on it alone.

No other split (history value, channel, newbie, zip, recency) shows FDR-significant modification.

---

## 10. Business implications

From `results/04_business.csv` (`scripts/04_business.py`), which reads the estimates rather than
re-estimating them.

| Per 100,000 customers targeted | Men's | Women's |
|---|---|---|
| Incremental visits | +7,659 [+6,995, +8,323] | +4,523 [+3,889, +5,157] |
| Incremental orders | +681 [+500, +861] | +311 [+150, +472] |
| Incremental revenue | +$76,983 [+$48,513, +$105,452] | +$42,441 [+$16,895, +$67,987] |
| **Revenue per e-mail sent** | **+$0.770 [+$0.485, +$1.055]** | **+$0.424 [+$0.169, +$0.680]** |

- **Breakeven unit cost.** The dataset contains no campaign cost, so return on investment **cannot** be
  computed and I do not claim one. What can be said: as long as fully loaded cost per e-mail sent stays below
  **$0.77** for the Men's campaign and **$0.42** for the Women's campaign, each program is gross-profitable.
  This is a revenue threshold, not a profit threshold — cost of goods must be deducted before the true
  breakeven.
- **Programme choice.** Sending the Women's campaign instead of the Men's forgoes about **$34,500 of revenue
  and 369 orders per 100,000 customers**, with a wide interval on revenue ([−$65,828, −$3,255]) and a firmer
  one on orders ([−564, −174]).
- **Targeting beats switching.** Because the Women's campaign's weakness is concentrated in customers with no
  women's-merchandise history (§9), a relevant segment rule is likely worth more than a blanket choice
  between the two creatives. The size of that gain is not estimated here.
- **Scale caveat.** These are per-customer effects over one campaign window, measured on this retailer's
  file. They are not annualised and should not be extrapolated to a different list without re-testing.

---

## 11. Verification

**163 of 163 checks passed** (`results/05_verification.csv`, `logs/05_verify.log`). The verification script
recomputes the published numbers through a different code path: the CSV is parsed with the standard library,
and estimates, HC3 variances, Holm adjustments, Wilson intervals, the two-part identity, the ANCOVA
coefficients and every business conversion are rebuilt from closed-form algebra with NumPy. `statsmodels` is
never imported; `scipy` supplies only t/normal distribution functions.

| Group | Checks | Result | What it proves |
|---|---|---|---|
| V01 | 3 | pass | Input file hash unchanged before and after all work |
| V02 | 15 | pass | Arm sizes, rates and means reproduce `00_descriptives.csv` |
| V03 | 6 | pass | Six point estimates reproduce to ≤1.5e-12 |
| V04 | 6 | pass | Six HC3 SEs reproduce to ≤7.1e-14 |
| V05 | 24 | pass | CIs, p-values and df reproduce |
| V06 | 6 | pass | Holm-adjusted p reproduce exactly |
| V07 | 18 | pass | ANCOVA coefficients, SEs and p reproduce via an explicit design matrix |
| V08 | 18 | pass | Wilson intervals reproduce to ≤1.8e-15 |
| V09 | 24 | pass | Two-part identity residuals are 0 (≤1.1e-16) and totals reconcile |
| V10 | 19 | pass | All 19 business figures reconcile |
| V11 | 8 | pass | Internal consistency (subset relations, CI brackets estimate, Holm ≥ raw, adjusted vs unadjusted) |
| V12 | 2 | pass | Explicit label permutation vs hypergeometric p agree (Δ = 5.0e-04); published permutation p reproduced |
| V13 | 14 | pass | Re-running stages 1 and 2 produces byte-identical outputs |

Reproducible independently by running the six scripts in `scripts/` in order; see `logs/environment.txt`.

**Two failures were found and fixed during verification** (full record in `mistakes.md`):

- **M04** — CIs used a t reference distribution while p-values came from statsmodels' normal-based HC3
  covariance. Caught by V05 (3 of 6 tests failed at the 1e-7 level). Standardised on the normal
  approximation; retested, 24/24 and 18/18 pass. No estimate or significance decision changed.
- **M05** — V02's tolerance was tighter than the 4-dp rounding of the descriptive table it was checking.
  A test defect, not a data defect; tolerance corrected and justified.

A further coding bug (**M01**: pandas `.T` resolved to the DataFrame transpose instead of the treatment
column) was caught by an exception on the first execution, before any result was written.

---

## 12. Limitations and unresolved methodological concerns

Stated plainly, because these are the places where I am not sure.

1. **The randomisation is assumed, not established** (§3). Everything causal here depends on it. Balance of
   11 covariates (max |SMD| = 0.0116) is consistent with randomisation but cannot prove it.
2. **The $499 cap on `spend` is real and material.** Twelve observations sit at exactly the maximum. Dropping
   them lowers the spend effect by 11–12% (Men's $0.770 → $0.677). The cap truncates the largest baskets, so
   the headline understates the true spend effect if anything; but the reported CI understates uncertainty
   about the tail.
3. **The spend estimates rest on a few hundred spenders** (267/189/122). A handful of large baskets drives the
   mean. Bootstrap and analytical intervals agree, which is reassuring, but power is limited: the MDE is
   $0.37–$0.41 per customer, and the Women's estimate ($0.424) sits barely above it.
4. **No customer ID, so the 6,562 duplicated records cannot be adjudicated.** They are confined to
   zero-conversion rows, which means de-duplication selects on the outcome. I retained them; a reader who
   prefers de-duplication should know it would move conversion and spend by ~11% (§8). This is the single
   most consequential unresolved data question.
5. **Outcome semantics are inferred.** `visit` and `spend` windows, and whether `spend` is gross merchandise
   value or net revenue, are not verifiable from the file. All magnitudes inherit that ambiguity.
6. **ITT only.** No delivery, open or click data exist, so a null or weak effect cannot be separated into
   "not delivered", "delivered but ignored" and "delivered and disliked".
7. **One campaign window, one retailer, one creative per arm.** No persistence, fatigue, halo or
   cannibalisation is observable, and external validity beyond this file is unknown.
8. **The head-to-head revenue gap is fragile** (p = 0.030; fails Bonferroni across the three head-to-head
   tests at 0.091, §6). The visit and conversion gaps are not fragile.
9. **Subgroup results are exploratory.** 42 tests, one dataset, no pre-registration. The women's-merchandise
   moderation is large and mechanistically plausible, but the conversion version of it does not clear FDR and
   it needs a confirmation run.
10. **Multiplicity is controlled only for the six primary tests.** The permutation p-values are additional
    evidence, not a separate family; treating them as such would be double counting.
11. **Model dependence is low but not zero.** The LPM is a linear approximation; the logit AME check, the
    ANCOVA check, the permutation check and the bootstrap all agree with it, which is as much reassurance as
    this design can give.
12. **No LLM produced any number here.** All quantities come from the scripts listed in §13; the model wrote
    and ran the code only (`logs/environment.txt`).

---

## 13. Traceability map

Every number in this report comes from one of these files. Scripts read only `data/raw/…csv` and write only
to `results/` and `logs/`.

| Report section | Numbers from | Produced by |
|---|---|---|
| §2 data quality, arm sizes, descriptives, balance, duplicates | `results/00_quality_checks.csv`, `00_arm_sizes.csv`, `00_descriptives.csv`, `00_balance_smd.csv`, `00_balance_categorical.csv`, `00_duplicates.csv`, `00_duplicate_outcomes.csv` | `scripts/00_audit.py` |
| §4 power / MDE | `results/01_power_mde.csv` | `scripts/01_primary.py` |
| §5 primary table, ANCOVA, Wilson | `results/01_primary.csv`, `01_wilson.csv`, `01_ancova_full.csv` | `scripts/01_primary.py` |
| §5.1 permutation | `results/01_permutation.csv` | `scripts/01_primary.py` |
| §5.3 logit | `results/01_logit_ame.csv` | `scripts/01_primary.py` |
| §6 head-to-head | `results/01_headtohead.csv` | `scripts/01_primary.py` |
| §7 spending decomposition, bootstrap | `results/02_two_part.csv`, `02_bootstrap.csv`, `02_spend_distribution.csv` | `scripts/02_spend.py` |
| §8 sensitivity | `results/02_sensitivity.csv` | `scripts/02_spend.py` |
| §9 heterogeneity | `results/03_interaction_tests.csv`, `03_heterogeneity.csv` | `scripts/03_heterogeneity.py` |
| §10 business | `results/04_business.csv` | `scripts/04_business.py` |
| §11 verification | `results/05_verification.csv`, `05_determinism.csv` | `scripts/05_verify.py` |
| Figures | `results/figures/04_forest_primary.png`, `04_rates_by_arm.png` | `scripts/04_business.py` |

Decision log: `decisions.md` (D01–D18). Error log: `mistakes.md` (M01–M05). Plan: `plan.md`.
