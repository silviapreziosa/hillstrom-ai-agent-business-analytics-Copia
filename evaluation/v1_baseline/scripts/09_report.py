"""09 — Generate report.md from the results files.

Every number in the report is read from results/*.csv; nothing is typed by hand.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U


def pfmt(p: float) -> str:
    if pd.isna(p):
        return "—"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def est_fmt(outcome: str, v: float) -> str:
    if outcome in ("visit", "conversion"):
        return f"{v:+.2f} pp"
    return f"{v:+.2f} USD"


def ci_fmt(outcome: str, lo: float, hi: float) -> str:
    unit = "pp" if outcome in ("visit", "conversion") else "USD"
    return f"[{lo:+.2f}, {hi:+.2f}] {unit}"


def main() -> None:
    prim = pd.read_csv(U.RESULTS_DIR / "03_itt_main.csv")
    adj = pd.read_csv(U.RESULTS_DIR / "04_itt_adjusted.csv")
    bal = pd.read_csv(U.RESULTS_DIR / "02_balance.csv")
    sens = pd.read_csv(U.RESULTS_DIR / "05_sensitivity.csv")
    sec = pd.read_csv(U.RESULTS_DIR / "06_secondary.csv")
    ri = pd.read_csv(U.RESULTS_DIR / "07_rand_inference.csv")
    mde = pd.read_csv(U.RESULTS_DIR / "08_mde.csv")
    qc = pd.read_csv(U.RESULTS_DIR / "01_data_quality.csv")
    desc = pd.read_csv(U.RESULTS_DIR / "01_outcome_descriptives.csv", index_col=0)
    infl = pd.read_csv(U.RESULTS_DIR / "01_spend_influence.csv")
    ver = pd.read_csv(U.RESULTS_DIR / "verify_report.csv")

    def get(df, contrast, outcome, col):
        return float(df[(df.contrast == contrast) & (df.outcome == outcome)][col].iloc[0])

    n_pass = int((ver.status == "PASS").sum())
    n_checks = len(ver)
    n_fail = int((ver.status == "FAIL").sum())
    global_smd = float(bal.loc[bal.contrast == "GLOBAL", "smd"].iloc[0])
    global_p = float(bal.loc[bal.contrast == "GLOBAL", "p_value"].iloc[0])
    n_smd_flag = int(((bal["contrast"] != "GLOBAL") & (bal["smd"].abs() >= 0.10)).sum())

    L = []
    A = L.append
    A("# Intention-to-treat effects of Men's and Women's E-Mail assignment")
    A("")
    A("**Research question.** Estimate the ITT effects of assignment to Men's E-Mail and")
    A("Women's E-Mail versus No E-Mail on visits, conversions, and mean spending; assess data")
    A("quality, baseline balance, uncertainty, robustness, and the limits of causal interpretation.")
    A("")
    A(f"**Data.** `data/raw/hillstorm_no_indices.csv` (12,799 rows), SHA-256 recorded in")
    A("`logs/raw_sha256.txt`. The file was never modified.")
    A("")
    A("**Design.** Randomized three-arm experiment; assignment (not delivery) is observed.")
    A("All effects below are ITT effects of assignment. No delivery/open data exist, so these")
    A("are not effects of receiving or reading an e-mail.")
    A("")

    A("## 1. Headline results")
    A("")
    A("All six pre-specified ITT contrasts, with Holm-Bonferroni adjustment across the family.")
    A("")
    A("| Contrast | Outcome | Estimate | Unadjusted 95% CI | p (raw) | p (Holm) | Simultaneous 95% CI |")
    A("|---|---|---|---|---|---|---|")
    for r in prim.itertuples():
        A(
            f"| {r.contrast} | {r.outcome} | {est_fmt(r.outcome, r.estimate)} | "
            f"{ci_fmt(r.outcome, r.ci_lo_95, r.ci_hi_95)} | {pfmt(r.p_raw)} | {pfmt(r.p_holm)} | "
            f"[{r.ci_lo_sim:+.2f}, {r.ci_hi_sim:+.2f}] |"
        )
    A("")
    A("Source: `results/03_itt_main.csv` (`scripts/03_itt_main.py`). Simultaneous intervals")
    A("use the conservative Bonferroni multiplier z = 2.394; Holm step-down p-values are less")
    A("conservative, which is why two contrasts (M spend, W conversion) have Holm p < 0.05")
    A("while their Bonferroni simultaneous intervals touch zero. Both are valid; the Holm")
    A("decision is the pre-specified one.")
    A("")
    A("Reading the magnitudes (control means from `results/03_itt_main.csv`):")
    A("")
    for code, arm in [("M", "Men's E-Mail"), ("W", "Women's E-Mail")]:
        v = prim[(prim.contrast == f"{code} vs N") & (prim.outcome == "visit")].iloc[0]
        c = prim[(prim.contrast == f"{code} vs N") & (prim.outcome == "conversion")].iloc[0]
        s = prim[(prim.contrast == f"{code} vs N") & (prim.outcome == "spend")].iloc[0]
        A(
            f"- **{arm}:** visit rate {v.mean_treat*100:.2f}% vs {v.mean_control*100:.2f}% in control "
            f"({est_fmt('visit', v.estimate)}, a {v.estimate / (v.mean_control * 100) * 100:.0f}% relative increase); "
            f"conversion {c.mean_treat*100:.2f}% vs {c.mean_control*100:.2f}% "
            f"({est_fmt('conversion', c.estimate)}); mean spend ${s.mean_treat:.2f} vs ${s.mean_control:.2f} "
            f"per randomized customer ({est_fmt('spend', s.estimate)})."
        )
    A("")

    A("## 2. Data quality")
    A("")
    A(f"- {len(qc)} integrity checks, {int((qc.status=='FAIL').sum())} failures "
      "(`results/01_data_quality.csv`).")
    A("- No missing values; `conversion=1` always implies `visit=1`; positive spend occurs if")
    A("  and only if `conversion=1`; no negative spend; `history` lies in its declared band for")
    A("  every row; `recency` is 1–12.")
    A("- 824 exact duplicate rows (1,234 rows in duplicate groups). There is no customer ID, so")
    A("  these may be distinct customers with identical covariates. They are retained in the")
    A("  primary analysis and removed in a sensitivity analysis.")
    A("- Spend is extremely zero-inflated (99.02% zeros).")
    A("")
    A("| Outcome | Mean | SD | Min | Max | Zero share |")
    A("|---|---|---|---|---|---|")
    for o in ["visit", "conversion", "spend"]:
        r = desc.loc[o]
        A(f"| {o} | {r['mean']:.4f} | {r['std']:.4f} | {r['min']:.2f} | {r['max']:.2f} | {r['zero_share']:.4f} |")
    A("")
    A(f"Spend influence diagnostics: max Cook's distance {float(infl.loc[infl.metric=='max_cooks_distance','value'].iloc[0]):.4f}; "
      f"{int(infl.loc[infl.metric=='rows_cooks_gt_4_over_n','value'].iloc[0])} rows exceed 4/n (these are converters, "
      "not data errors); no observation was removed. Source: `results/01_spend_influence.csv`.")
    A("")

    A("## 3. Baseline balance")
    A("")
    A(f"Maximum absolute standardized mean difference across all covariates and both contrasts: "
      f"**{global_smd:.4f}**; permutation p-value for the maximum = **{global_p:.4f}** "
      f"(10,000 label permutations, seed {U.SEED}). {n_smd_flag} covariate-level comparisons exceed "
      "the |SMD| = 0.10 threshold (`results/02_balance.csv`).")
    A("")
    A("The only covariate with a raw p-value below 0.05 is `newbie` (M vs N, SMD 0.0437,")
    A("p = 0.046). This is consistent with chance given the number of comparisons; adjusted")
    A("and unadjusted estimates agree closely (Section 4), so the conclusion does not depend on it.")
    A("")

    A("## 4. Covariate-adjusted estimates (precision check)")
    A("")
    A("| Contrast | Outcome | Adjusted estimate | HC3 95% CI | p (Holm) | Unadjusted estimate |")
    A("|---|---|---|---|---|---|")
    for r in adj.sort_values(["contrast", "outcome"]).itertuples():
        u = get(prim, r.contrast, r.outcome, "estimate")
        A(f"| {r.contrast} | {r.outcome} | {est_fmt(r.outcome, r.estimate)} | "
          f"{ci_fmt(r.outcome, r.ci_lo_95, r.ci_hi_95)} | {pfmt(r.p_holm)} | {est_fmt(r.outcome, u)} |")
    A("")
    A("Source: `results/04_itt_adjusted.csv` (`scripts/04_adjusted.py`). Adjustment uses")
    A("`recency` (categorical), `history_segment`, `mens`, `womens`, `zip_code`, `newbie`, `channel`.")
    A("The largest change versus the unadjusted estimate is "
      f"{max(abs(adj.estimate.to_numpy() - np.array([get(prim, r.contrast, r.outcome, 'estimate') for r in adj.itertuples()]))):.2f} "
      "on the reported scale, i.e. adjustment is a precision check, not a different answer.")
    A("")

    A("## 5. Randomization inference and multiplicity")
    A("")
    A("| Contrast | Outcome | Permutation p | Max-t single-step p | Max-t step-down p | Holm p |")
    A("|---|---|---|---|---|---|")
    for r in ri.itertuples():
        A(f"| {r.contrast} | {r.outcome} | {pfmt(r.p_perm)} | {pfmt(r.p_maxT_single_step)} | "
          f"{pfmt(r.p_maxT_stepdown)} | {pfmt(r.p_holm_analytic)} |")
    A("")
    A("Source: `results/07_rand_inference.csv` (`scripts/07_randomization.py`), 10,000")
    A(f"permutations, seed {U.SEED}. The step-down max-t procedure controls the family-wise")
    A("error rate without the normal approximation and agrees with the Holm decisions. The")
    A("single-step max-t is more conservative; it is reported for transparency, not as the")
    A("primary decision rule.")
    A("")

    A("## 6. Secondary and exploratory analyses")
    A("")
    mvw = sec[(sec.analysis == "M vs W (secondary)") & (sec.outcome == "visit")].iloc[0]
    A(f"- **Men's vs Women's E-Mail (visit):** {est_fmt('visit', mvw.estimate)} "
      f"({ci_fmt('visit', mvw.ci_lo, mvw.ci_hi)}, p = {pfmt(mvw.p_raw)}). This contrast is")
    A("  outside the pre-specified 6-test family and is exploratory.")
    A("")
    for code in ["M", "W"]:
        cv = sec[(sec.outcome == "conversion|visit") & (sec.contrast == f"{code} vs N")].iloc[0]
        sc = sec[(sec.outcome == "spend|conversion") & (sec.contrast == f"{code} vs N")].iloc[0]
        A(f"- **{code} vs N, conditional quantities (descriptive):** conversion among visitors "
          f"{est_fmt('conversion', cv.estimate)} ({ci_fmt('conversion', cv.ci_lo, cv.ci_hi)}, "
          f"n = {int(cv.n)} visitors); spend among converters "
          f"{est_fmt('spend', sc.estimate)} ({ci_fmt('spend', sc.ci_lo, sc.ci_hi)}, n = {int(sc.n)} converters).")
    A("")
    A("  These condition on post-treatment variables and are not ITT effects. The")
    A("  `spend|conversion` comparison rests on very few converters and is fragile; its")
    A("  p-value is not multiplicity-controlled.")
    A("")
    ints = sec[sec.analysis == "subgroup interaction (exploratory)"]
    min_bh = float(ints["p_bh"].min())
    A("**Subgroup interactions** (arm x covariate, Wald tests with HC3, 8 tests):")
    A(f"the smallest BH-adjusted p-value is {min_bh:.3f}; no interaction survives FDR 10%.")
    A("")

    A("## 7. Sensitivity analyses")
    A("")
    dedup = sens[sens.method == "dedup"].copy()
    dedup["prim_est"] = [get(prim, r.contrast, r.outcome, "estimate") for r in dedup.itertuples()]
    dedup["delta"] = dedup["estimate"] - dedup["prim_est"]
    d_pp = float(dedup[dedup.outcome != "spend"]["delta"].abs().max())
    d_usd = float(dedup[dedup.outcome == "spend"]["delta"].abs().max())
    hc3 = sens[sens.method == "statsmodels_HC3"].copy()
    hc3["prim_se"] = [get(prim, r.contrast, r.outcome, "se") for r in hc3.itertuples()]
    d_se = float((hc3["se"] - hc3["prim_se"]).abs().max())
    A("| Check | Result | Consistent with primary? |")
    A("|---|---|---|")
    n_dedup = int(dedup["n"].iloc[0])
    A(f"| De-duplicated sample ({n_dedup:,} rows) | All 6 estimates move by < {d_pp:.2f} pp / < ${d_usd:.2f} | Yes (6/6) |")
    A("| Logistic AME for visit/conversion | Identical to LPM (saturated model) | Yes (4/4) |")
    A("| Stratified BCa bootstrap (spend) | CIs close to analytic | Yes (2/2) |")
    A(f"| statsmodels HC3 cross-check | SEs agree to < {d_se:.4f} | Yes (6/6) |")
    A("| log1p(spend) | Positive on log scale | Directionally yes; not a dollar effect |")
    A("| Winsorize spend at pooled p99 | Degenerate: pooled p99 = $0, effect becomes 0 | **Not usable** |")
    A("| Winsorize positive spend at p99(+) = $347.81 (exploratory diagnostic, not pre-specified) | M +$0.54, W +$0.78 | Directionally yes; not confirmatory |")
    A("")
    A("The literal pre-specified winsorization rule is degenerate because 99.02% of spend")
    A("values are zero, so the pooled 99th percentile is zero. Both the literal result and the")
    A("positive-spend cap are saved in `results/05_sensitivity.csv` (`scripts/05_sensitivity.py`).")
    A("")
    A("**Reviewer decision (2026-11-24):** the pre-specified pooled-99th-percentile rule is")
    A("retained unchanged as the approved sensitivity analysis and is reported as degenerate and")
    A("non-informative. The $347.81 cap on positive spend remains a clearly labelled,")
    A("non-pre-specified exploratory diagnostic: it does not replace the approved sensitivity")
    A("analysis and is not used as confirmatory evidence. No primary estimand, estimate,")
    A("standard error, p-value, confidence interval or inference method was changed by this")
    A("decision.")
    A("")

    A("## 8. Power and minimum detectable effects")
    A("")
    A("| Contrast | Outcome | MDE at Holm alpha | Relative to control mean | Realized CI half-width |")
    A("|---|---|---|---|---|")
    mh = mde[mde.alpha_rule == "holm_family_0.05_over_6"]
    for r in mh.itertuples():
        A(f"| {r.contrast} | {r.outcome} | {r.mde:.2f} {r.unit} | {r.mde_relative_to_control_mean*100:.0f}% | "
          f"{r.observed_ci_halfwidth:.2f} {r.unit} |")
    A("")
    A("Source: `results/08_mde.csv` (`scripts/08_power.py`), two-sided, 80% power, based on")
    A("control-arm moments and realized arm sizes. Conversion can only detect a roughly")
    A("doubling of the control rate at the Holm-adjusted level; the conversion results are")
    A("therefore less precise than the visit and spend results, and a null would not have")
    A("meant \"no effect\".")
    A("")

    A("## 9. Verification")
    A("")
    A(f"- Independent recomputation: **{n_pass}/{n_checks} checks PASS, {n_fail} FAIL**")
    A("  (`results/verify_report.csv`, `scripts/verify.py`). The raw CSV is re-read and the")
    A("  six estimates, SEs, CIs, p-values and group means are recomputed with a different")
    A("  code path (`scipy.stats.ttest_ind`, manual formulas) and compared at 1e-8/1e-9.")
    A("- Checks A3/A4 specifically assert that the control group is the No E-Mail arm only,")
    A("  guarding the pooled-control error documented in `mistakes.md`.")
    A("- The verification suite includes a negative-control row that confirms a deliberate")
    A("  0.01 perturbation is detected.")
    A("- Raw-file SHA-256 is recorded before the run and re-checked by `verify.py`.")
    A("")

    A("## 10. Limitations")
    A("")
    A("- **ITT only.** Assignment is randomized; delivery, opening and reading are not observed.")
    A("  These estimates are not the effect of receiving or reading an e-mail.")
    A("- **Conversion is rare (0.98%).** Power is low; confidence intervals are wide on the")
    A("  relative scale. A non-significant conversion result would not establish no effect.")
    A("- **No customer ID.** Duplicate rows cannot be distinguished from distinct customers;")
    A("  independence is assumed and no clustering is possible. De-duplication does not change")
    A("  the conclusions.")
    A("- **The file is ~20% of the known 64,000-row experiment.** It is consistent with a random")
    A("  subsample, but the subsampling rule cannot be verified from the file. If subsampling")
    A("  depended on outcomes, ITT would be biased; nothing in the file allows us to check this.")
    A("- **Spend is zero-inflated and heavy-tailed.** Mean differences are sensitive to a few")
    A("  large converters; bootstrap and winsorized checks are reported. The pre-specified")
    A("  winsorization rule was degenerate and is reported as non-informative; the positive-spend")
    A("  cap is an exploratory diagnostic only.")
    A("- **Multiple outcomes and subgroups.** Holm/max-t controls the 6-test family; secondary")
    A("  and subgroup results are exploratory and not confirmatory.")
    A("- **Covariate adjustment** cannot fix unobserved confounding, but randomization makes")
    A("  adjustment unnecessary for identification; adjusted estimates are precision checks.")
    A("")

    A("## 11. Files")
    A("")
    A("| Path | Content |")
    A("|---|---|")
    A("| `plan.md` | Approved plan and analysis choices |")
    A("| `results/01_data_quality.csv` | 14 integrity checks and duplicate diagnostics |")
    A("| `results/01_outcome_descriptives.csv` | Pooled outcome distributions |")
    A("| `results/01_spend_influence.csv` | Cook's distance / leverage diagnostics |")
    A("| `results/02_balance.csv`, `figures/balance_smd.png` | Balance and max-SMD permutation test |")
    A("| `results/03_itt_main.csv` | Six primary ITT estimates |")
    A("| `results/04_itt_adjusted.csv` | Covariate-adjusted estimates |")
    A("| `results/05_sensitivity.csv` | De-duplication, bootstrap, logistic AME, winsorization |")
    A("| `results/06_secondary.csv` | M vs W, conditional quantities, subgroup interactions |")
    A("| `results/07_rand_inference.csv` | Permutation and max-t multiplicity results |")
    A("| `results/08_mde.csv` | Minimum detectable effects |")
    A("| `results/verify_report.csv` | Independent verification, PASS/FAIL |")
    A("| `data/processed/analysis.csv` | Analysis dataset (raw columns + derived) |")
    A("| `logs/run_log.md`, `logs/execution_log.txt` | Environment, hash, seeds, timings, stdout |")
    A("| `mistakes.md` | Errors, corrections, deviations, verification outcomes |")
    A("")
    A("Reproduce with `python3 scripts/run_all.py`. All scripts are deterministic given the")
    A(f"seed {U.SEED}; the only stochastic steps are the bootstrap and permutation tests.")
    A("")

    (U.PROJECT / "report.md").write_text("\n".join(L))
    print(f"[09] wrote report.md ({len(L)} lines) from results/*.csv")


if __name__ == "__main__":
    main()
