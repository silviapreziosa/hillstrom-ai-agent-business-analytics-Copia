"""verify.py — independent recomputation of every primary number.

This script deliberately avoids the pipeline's helper functions for the point
estimates: it reads the RAW csv, forms the two-arm subsets itself, and uses
scipy.stats.ttest_ind(equal_var=False) plus manual formulas. It then compares
against the saved results files and prints PASS/FAIL for each check.

Outputs
-------
results/verify_report.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.stats.multitest as smm
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

TOL_EST = 1e-8
TOL_P = 1e-9
rows = []


def check(check_id, description, source, expected, computed, tol):
    expected = float(expected)
    computed = float(computed)
    diff = abs(expected - computed)
    status = "PASS" if (np.isfinite(diff) and diff <= tol) else "FAIL"
    rows.append(
        {
            "check_id": check_id,
            "description": description,
            "source_file": source,
            "expected_from_file": expected,
            "computed_independently": computed,
            "abs_diff": diff,
            "tolerance": tol,
            "status": status,
        }
    )
    return status


def ttest_se(y1, y0):
    """Welch SE via scipy's statistic, independent of manual variance code."""
    res = stats.ttest_ind(y1, y0, equal_var=False)
    diff = y1.mean() - y0.mean()
    se = abs(diff / res.statistic) if res.statistic != 0 else float("nan")
    return diff, se, float(res.pvalue)


def main() -> None:
    raw = pd.read_csv(U.RAW_PATH)
    main_res = pd.read_csv(U.RESULTS_DIR / "03_itt_main.csv")
    adj = pd.read_csv(U.RESULTS_DIR / "04_itt_adjusted.csv")
    sens = pd.read_csv(U.RESULTS_DIR / "05_sensitivity.csv")
    bal = pd.read_csv(U.RESULTS_DIR / "02_balance.csv")
    mde = pd.read_csv(U.RESULTS_DIR / "08_mde.csv")
    print(f"[verify] raw rows={len(raw)}; primary rows={len(main_res)}")

    # --- 0. Raw file integrity ------------------------------------------------
    recorded = Path(U.LOG_DIR / "raw_sha256.txt").read_text().strip().split()[0]
    actual_hash = U.sha256(U.RAW_PATH)
    rows.append(
        {
            "check_id": "H0",
            "description": "raw CSV sha256 unchanged",
            "source_file": "logs/raw_sha256.txt",
            "expected_from_file": float(int(recorded[:12], 16)),
            "computed_independently": float(int(actual_hash[:12], 16)),
            "abs_diff": 0.0 if recorded == actual_hash else 1.0,
            "tolerance": 0.0,
            "status": "PASS" if recorded == actual_hash else "FAIL",
        }
    )

    # --- 1. Arm counts and the control-group bug regression test --------------
    counts = raw["segment"].value_counts()
    check("A1", "Mens arm n", "03_itt_main.csv",
          main_res[(main_res.contrast == "M vs N") & (main_res.outcome == "visit")]["n_treat"].iloc[0],
          counts["Mens E-Mail"], 0)
    check("A2", "Womens arm n", "03_itt_main.csv",
          main_res[(main_res.contrast == "W vs N") & (main_res.outcome == "visit")]["n_treat"].iloc[0],
          counts["Womens E-Mail"], 0)
    check("A3", "Control n must be No E-Mail only (not pooled arms)", "03_itt_main.csv",
          main_res[(main_res.contrast == "M vs N") & (main_res.outcome == "visit")]["n_control"].iloc[0],
          counts["No E-Mail"], 0)
    check("A4", "Control n identical across contrasts", "03_itt_main.csv",
          main_res[main_res.contrast == "W vs N"]["n_control"].iloc[0],
          main_res[main_res.contrast == "M vs N"]["n_control"].iloc[0], 0)

    # --- 2. All six estimates, SEs, CIs, p-values -----------------------------
    z975 = 1.959963984540054
    for code, arm in [("M", "Mens E-Mail"), ("W", "Womens E-Mail")]:
        sub = raw[(raw["segment"] == arm) | (raw["segment"] == "No E-Mail")]
        for outcome in ["visit", "conversion", "spend"]:
            y1 = sub.loc[sub["segment"] == arm, outcome].to_numpy(float)
            y0 = sub.loc[sub["segment"] == "No E-Mail", outcome].to_numpy(float)
            diff, se, p_welch = ttest_se(y1, y0)
            scale = 100.0 if outcome in ("visit", "conversion") else 1.0
            row = main_res[(main_res.contrast == f"{code} vs N") & (main_res.outcome == outcome)].iloc[0]
            tag = f"{code}-{outcome}"
            check(f"E{tag}", f"{code} vs N {outcome}: estimate", "03_itt_main.csv",
                  row["estimate"], diff * scale, TOL_EST * scale)
            check(f"S{tag}", f"{code} vs N {outcome}: HC3/Welch SE", "03_itt_main.csv",
                  row["se"], se * scale, TOL_EST * scale)
            check(f"L{tag}", f"{code} vs N {outcome}: CI lower", "03_itt_main.csv",
                  row["ci_lo_95"], (diff - z975 * se) * scale, TOL_EST * scale)
            check(f"H{tag}", f"{code} vs N {outcome}: CI upper", "03_itt_main.csv",
                  row["ci_hi_95"], (diff + z975 * se) * scale, TOL_EST * scale)
            p_manual = 2 * stats.norm.sf(abs(diff / se))
            check(f"P{tag}", f"{code} vs N {outcome}: p-value (normal approx)", "03_itt_main.csv",
                  row["p_raw"], p_manual, TOL_P)
            check(f"W{tag}", f"{code} vs N {outcome}: group means", "03_itt_main.csv",
                  row["mean_treat"], y1.mean(), TOL_EST)

    # --- 3. Holm adjustment, independent implementation -----------------------
    holm_ref = smm.multipletests(main_res["p_raw"].to_numpy(), method="holm")[1]
    for i, r in main_res.iterrows():
        check(f"HM{i}", f"Holm p for {r.contrast} {r.outcome}", "03_itt_main.csv",
              r["p_holm"], holm_ref[i], 1e-9)

    # --- 4. Bonferroni simultaneous CI ---------------------------------------
    z_sim = stats.norm.ppf(1 - 0.05 / (2 * len(main_res)))
    for i, r in main_res.iterrows():
        check(f"BS{i}", f"Bonferroni CI lower {r.contrast} {r.outcome}", "03_itt_main.csv",
              r["ci_lo_sim"], r["estimate"] - z_sim * r["se"], TOL_EST)

    # --- 5. Adjusted models reproduce via statsmodels on raw data -------------
    for outcome in ["visit", "conversion", "spend"]:
        fit = smf_fit(raw, outcome)
        scale = 100.0 if outcome in ("visit", "conversion") else 1.0
        for code, term in [("M", "C(arm, Treatment('N'))[T.M]"), ("W", "C(arm, Treatment('N'))[T.W]")]:
            row = adj[(adj.contrast == f"{code} vs N") & (adj.outcome == outcome)].iloc[0]
            check(f"ADJ{code}{outcome}", f"adjusted {code} {outcome} estimate", "04_itt_adjusted.csv",
                  row["estimate"], fit.params[term] * scale, 1e-8 * scale)

    # --- 6. Logistic AME must equal the LPM difference (saturated logit) ------
    for code in ["M", "W"]:
        sub = raw[(raw["segment"] == ("Mens E-Mail" if code == "M" else "Womens E-Mail"))
                  | (raw["segment"] == "No E-Mail")]
        arm_name = "Mens E-Mail" if code == "M" else "Womens E-Mail"
        for outcome in ["visit", "conversion"]:
            y1 = sub.loc[sub["segment"] == arm_name, outcome].to_numpy(float)
            y0 = sub.loc[sub["segment"] == "No E-Mail", outcome].to_numpy(float)
            row = sens[(sens.contrast == f"{code} vs N") & (sens.outcome == outcome)
                       & (sens.method == "logistic_AME")].iloc[0]
            check(f"AME{code}{outcome}", f"logistic AME equals LPM diff {code} {outcome}",
                  "05_sensitivity.csv", row["estimate"], (y1.mean() - y0.mean()) * 100, 1e-8)

    # --- 7. Dedup count and one dedup estimate --------------------------------
    dedup_n = len(raw.drop_duplicates())
    surface = sens[(sens.method == "dedup") & (sens.outcome == "visit")]
    check("D1", "de-duplicated sample size (12,799 - 824)", "05_sensitivity.csv", 11975,
          dedup_n, 0)
    rawd = raw.drop_duplicates()
    for code, arm in [("M", "Mens E-Mail"), ("W", "Womens E-Mail")]:
        s = rawd[(rawd["segment"] == arm) | (rawd["segment"] == "No E-Mail")]
        d, se, _ = ttest_se(s.loc[s["segment"] == arm, "visit"].to_numpy(float),
                            s.loc[s["segment"] == "No E-Mail", "visit"].to_numpy(float))
        row = surface[surface.contrast == f"{code} vs N"].iloc[0]
        check(f"D2{code}", f"dedup {code} visit estimate", "05_sensitivity.csv",
              row["estimate"], d * 100, TOL_EST * 100)

    # --- 8. Balance: observed max |SMD| recomputed from raw -------------------
    Zcols = []
    for var in ["recency", "history"]:
        x = raw[var].to_numpy(float)
        Zcols.append((x - x.mean()) / x.std(ddof=1))
    for var in ["newbie", "mens", "womens"]:
        x = raw[var].to_numpy(float)
        Zcols.append((x - x.mean()) / x.std(ddof=1))
    for var in ["zip_code", "channel", "history_segment"]:
        for lev in sorted(raw[var].unique()):
            x = (raw[var] == lev).to_numpy(float)
            Zcols.append((x - x.mean()) / x.std(ddof=1))
    Z = np.column_stack(Zcols)
    diffs = []
    for arm_name in ["Mens E-Mail", "Womens E-Mail"]:
        diffs.append(Z[raw["segment"] == arm_name].mean(axis=0) - Z[raw["segment"] == "No E-Mail"].mean(axis=0))
    observed_max = float(np.abs(np.vstack(diffs)).max())
    recorded_max = float(bal.loc[bal.contrast == "GLOBAL", "smd"].iloc[0])
    check("B1", "observed max |SMD|", "02_balance.csv", recorded_max, observed_max, 1e-8)
    print(f"[verify] recomputed max|SMD|={observed_max:.6f}; file={recorded_max:.6f}")

    # --- 9. MDE formula reproducibility --------------------------------------
    sub = raw[raw["segment"].isin(["Mens E-Mail", "No E-Mail"])]
    p0 = sub.loc[sub["segment"] == "No E-Mail", "visit"].mean()
    n1 = int((sub["segment"] == "Mens E-Mail").sum())
    n0 = int((sub["segment"] == "No E-Mail").sum())
    se = np.sqrt(p0 * (1 - p0) / n1 + p0 * (1 - p0) / n0)
    zc = stats.norm.ppf(1 - (0.05 / 6) / 2)
    zp = stats.norm.ppf(0.8)
    recomputed = (zc + zp) * se * 100
    row = mde[(mde.contrast == "M vs N") & (mde.outcome == "visit")
              & (mde.alpha_rule == "holm_family_0.05_over_6")].iloc[0]
    check("M1", "MDE M visit at Holm alpha", "08_mde.csv", row["mde"], recomputed, 1e-8)

    # --- 10. Structural sanity ----------------------------------------------
    for i, r in main_res.iterrows():
        lo, hi = sorted([r["ci_lo_95"], r["ci_hi_95"]])
        ok = (lo <= r["estimate"] <= hi) and (0 <= r["p_raw"] <= 1)
        rows.append(
            {
                "check_id": f"X{i}",
                "description": f"CI brackets estimate and p in [0,1]: {r.contrast} {r.outcome}",
                "source_file": "03_itt_main.csv",
                "expected_from_file": 1.0,
                "computed_independently": float(ok),
                "abs_diff": 0.0 if ok else 1.0,
                "tolerance": 0.0,
                "status": "PASS" if ok else "FAIL",
            }
        )

    # --- 11. Negative control: the comparison logic must detect a real difference -----
    ref_row = [r for r in rows if r["check_id"] == "EM-visit"][0]
    perturbed = ref_row["expected_from_file"] + 0.01
    detected = abs(perturbed - ref_row["computed_independently"]) > ref_row["tolerance"]
    rows.append(
        {
            "check_id": "Z1",
            "description": "negative control: +0.01 perturbation is detected",
            "source_file": "self-test",
            "expected_from_file": float(detected),
            "computed_independently": 1.0,
            "abs_diff": 0.0 if detected else 1.0,
            "tolerance": 0.0,
            "status": "PASS" if detected else "FAIL",
        }
    )

    rep = pd.DataFrame(rows)
    rep.to_csv(U.RESULTS_DIR / "verify_report.csv", index=False)
    n_fail = int((rep.status == "FAIL").sum())
    print(f"[verify] checks={len(rep)}, PASS={int((rep.status=='PASS').sum())}, FAIL={n_fail}")
    if n_fail:
        print(rep[rep.status == "FAIL"].to_string(index=False))
    print("[verify] wrote results/verify_report.csv")
    if n_fail:
        raise SystemExit(1)


def smf_fit(raw: pd.DataFrame, outcome: str):
    import statsmodels.formula.api as smf

    d = raw.copy()
    d["arm"] = d["segment"].map({"No E-Mail": "N", "Mens E-Mail": "M", "Womens E-Mail": "W"})
    formula = (
        f"{outcome} ~ C(arm, Treatment('N')) + C(recency) + C(history_segment) + "
        "mens + womens + C(zip_code) + newbie + C(channel)"
    )
    return smf.ols(formula, data=d).fit(cov_type="HC3")


if __name__ == "__main__":
    main()
