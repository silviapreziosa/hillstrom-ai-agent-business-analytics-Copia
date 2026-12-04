#!/usr/bin/env python3
"""Stage 1 - primary ITT analysis.

Contrasts : Mens E-Mail vs No E-Mail, Womens E-Mail vs No E-Mail
Outcomes  : visit (risk difference, pp), conversion (risk difference, pp),
            spend (difference in mean $ per customer)
Estimator : OLS linear probability / mean model with HC3 heteroskedasticity-robust SE,
            95% CI from t(df = n - k). Unadjusted = headline; ANCOVA = pre-specified check.
Inference : asymptotic HC3 Wald + design-based permutation test; Holm over 6 primary tests.

Input : data/raw/hillstorm_no_indices.csv (read-only)
Output: results/01_primary.csv, 01_wilson.csv, 01_ancova_full.csv, 01_logit_ame.csv,
        01_conversion_given_visit.csv, 01_power_mde.csv
Log   : logs/01_primary.log
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

SEED = 20261118
BIN_PERM = 100_000
SPEND_PERM = 20_000
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RES = ROOT / "results"
LOGS = ROOT / "logs"
RES.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)

CTRL = "No E-Mail"
CONTRASTS = [("Mens E-Mail", "Mens vs No E-Mail"), ("Womens E-Mail", "Womens vs No E-Mail")]
OUTCOMES = [("visit", "risk difference (pp)", 100.0),
            ("conversion", "risk difference (pp)", 100.0),
            ("spend", "mean difference ($/customer)", 1.0)]

_lines = []


def log(m=""):
    print(m)
    _lines.append(str(m))


rng = np.random.default_rng(SEED)


# ---------------------------------------------------------------- helpers
def wilson(k, n, alpha=0.05):
    z = stats.norm.ppf(1 - alpha / 2)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


def holm(pvals):
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for i, idx in enumerate(order):
        val = min(1.0, (m - i) * p[idx])
        running = max(running, val)
        adj[idx] = running
    return adj


def perm_binary(y, is_treat, B, rng):
    """Permutation test for a difference in proportions.

    Under random assignment the number of successes in the treated arm is
    hypergeometric(K, N, n_treat); sampling that distribution is exactly
    equivalent to permuting arm labels (decisions.md D10).
    """
    N = len(y)
    n_t = int(is_treat.sum())
    K = int(y.sum())
    k_obs = int(y[is_treat].sum())
    d_obs = k_obs / n_t - (K - k_obs) / (N - n_t)
    k_sim = rng.hypergeometric(K, N - K, n_t, size=B)
    d_sim = k_sim / n_t - (K - k_sim) / (N - n_t)
    p = (1 + int((np.abs(d_sim) >= abs(d_obs) - 1e-12).sum())) / (B + 1)
    return p, np.sqrt(p * (1 - p) / B)


def perm_spend(y, is_treat, B, rng, chunk=250):
    """Explicit label-permutation test for a difference in means (continuous outcome)."""
    y = np.asarray(y, float)
    N = len(y)
    n_t = int(is_treat.sum())
    d_obs = y[is_treat].mean() - y[~is_treat].mean()
    count = 0
    done = 0
    while done < B:
        b = min(chunk, B - done)
        r = rng.random((b, N))
        idx = np.argpartition(r, n_t - 1, axis=1)[:, :n_t]
        s = y[idx].sum(axis=1)
        d = s / n_t - (y.sum() - s) / (N - n_t)
        count += int((np.abs(d) >= abs(d_obs) - 1e-12).sum())
        done += b
    p = (1 + count) / (B + 1)
    return p, np.sqrt(p * (1 - p) / B)


def fit_ols(y, X, names):
    m = sm.OLS(y, X).fit(cov_type="HC3")
    return m


# ------------------------------------------------------------------- load
log("=" * 78)
log("STAGE 1 - PRIMARY ITT ANALYSIS")
log("=" * 78)
df = pd.read_csv(RAW)
log(f"rows loaded: {len(df)} (no filters applied at this stage)")
log(f"seed={SEED}  binary permutation draws={BIN_PERM}  spend permutation draws={SPEND_PERM}")
log(f"arms: " + ", ".join(f"{a}={int((df.segment==a).sum())}" for a in
                          ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]))

# ------------------------------------------------------- unadjusted models
rows, perm_rows, ancova_rows, logit_rows, ancova_full = [], [], [], [], []

for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])].copy()
    log(f"\n--- {label}: n_used={len(sub)} "
        f"(treated={int((sub.segment==t_arm).sum())}, control={int((sub.segment==CTRL).sum())}) "
        f"| filtered from {len(df)} by segment (analysis subset, not a data exclusion)")
    sub["T"] = (sub.segment == t_arm).astype(int)

    for yname, scale, mult in OUTCOMES:
        y = sub[yname].to_numpy(float)
        X = sm.add_constant(sub[["T"]].to_numpy(float))
        m = fit_ols(y, X, ["const", "T"])
        b = m.params[1]
        se = m.bse[1]
        df_res = m.df_resid
        # normal-approximation Wald interval (decisions.md D17): HC3 inference is asymptotic,
        # and the normal reference keeps the CI and the p-value on the same distribution
        zcrit = stats.norm.ppf(0.975)
        lo, hi = b - zcrit * se, b + zcrit * se
        p = 2 * stats.norm.sf(abs(b / se))
        ctrl_mean = y[sub["T"] == 0].mean()
        treat_mean = y[sub["T"] == 1].mean()

        if yname == "spend":
            p_perm, mcse = perm_spend(y, sub["T"].to_numpy(bool), SPEND_PERM, rng)
            perm_method = f"explicit label permutation, B={SPEND_PERM}"
        else:
            p_perm, mcse = perm_binary(y, sub["T"].to_numpy(bool), BIN_PERM, rng)
            perm_method = f"hypergeometric (equivalent to label permutation), B={BIN_PERM}"

        rows.append({
            "contrast": label, "outcome": yname, "scale": scale,
            "n_treated": int((sub["T"] == 1).sum()), "n_control": int((sub["T"] == 0).sum()),
            "treated_mean": treat_mean * mult, "control_mean": ctrl_mean * mult,
            "est": b * mult, "se": se * mult, "ci_lo": lo * mult, "ci_hi": hi * mult,
            "p_raw": p, "df_resid": df_res,
            "relative_lift_pct": (b / ctrl_mean * 100) if ctrl_mean else np.nan,
            "rel_ci_lo_pct": (lo / ctrl_mean * 100) if ctrl_mean else np.nan,
            "rel_ci_hi_pct": (hi / ctrl_mean * 100) if ctrl_mean else np.nan,
            "p_perm": p_perm, "p_perm_mcse": mcse, "perm_method": perm_method,
            "estimator": "OLS, HC3 robust SE, normal-approx 95% CI",
        })
        perm_rows.append({"contrast": label, "outcome": yname, "p_perm": p_perm,
                          "p_perm_mcse": mcse, "method": perm_method,
                          "draws": SPEND_PERM if yname == "spend" else BIN_PERM})
        log(f"  {yname:10s} {treat_mean*mult:9.4f} vs {ctrl_mean*mult:9.4f}  "
            f"diff={b*mult:+.4f}  se={se*mult:.4f}  CI=[{lo*mult:+.4f},{hi*mult:+.4f}]  "
            f"p={p:.3e}  p_perm={p_perm:.3e}")

# --------------------------------------------------- ANCOVA (pre-specified)
log("\n--- ANCOVA (pre-specified precision check; history continuous, history_segment excluded, "
    "see decisions.md D15)")
COV = "recency + history + newbie + mens + womens + C(zip_code) + C(channel)"
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])].copy()
    sub["T"] = (sub.segment == t_arm).astype(int)
    for yname, scale, mult in OUTCOMES:
        mod = smf.ols(f"{yname} ~ T + {COV}", data=sub).fit(cov_type="HC3")
        b, se = mod.params["T"], mod.bse["T"]
        zcrit = stats.norm.ppf(0.975)
        ancova_rows.append({
            "contrast": label, "outcome": yname,
            "est_adj": b * mult, "se_adj": se * mult,
            "ci_lo_adj": (b - zcrit * se) * mult, "ci_hi_adj": (b + zcrit * se) * mult,
            "p_adj_raw": 2 * stats.norm.sf(abs(b / se)), "r2": mod.rsquared,
            "n": int(mod.nobs),
        })
        log(f"  {yname:10s} adj diff={b*mult:+.4f}  se={se*mult:.4f}  p={mod.pvalues['T']:.3e}")
    # full coefficient table for the spend model (most likely to need scrutiny)
    mod = smf.ols(f"spend ~ T + {COV}", data=sub).fit(cov_type="HC3")
    for coef in mod.params.index:
        ancova_full.append({
            "contrast": label, "outcome": "spend", "term": coef,
            "coef": mod.params[coef], "se": mod.bse[coef], "p": mod.pvalues[coef],
        })

ancova = pd.DataFrame(ancova_rows)
pd.DataFrame(ancova_full).to_csv(RES / "01_ancova_full.csv", index=False)

# ------------------------------------------------ logit average marginal effects
log("\n--- logit average marginal effects (rare-event check on the LPM)")
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])].copy()
    sub["T"] = (sub.segment == t_arm).astype(int)
    for yname in ["visit", "conversion"]:
        mod = smf.logit(f"{yname} ~ T + {COV}", data=sub).fit(disp=0, cov_type="HC3", maxiter=200)
        me = mod.get_margeff(at="overall", method="dydx")
        idx = list(me.summary_frame().index).index("T")
        ame = me.margeff[idx] * 100
        ase = me.margeff_se[idx] * 100
        logit_rows.append({"contrast": label, "outcome": yname,
                           "ame_pp": ame, "ame_se_pp": ase,
                           "ame_ci_lo_pp": ame - 1.96 * ase, "ame_ci_hi_pp": ame + 1.96 * ase,
                           "p_ame": me.pvalues[idx],
                           "logit_coef_T": mod.params["T"], "logit_or_T": np.exp(mod.params["T"]),
                           "logit_p_T": mod.pvalues["T"]})
        log(f"  {yname:10s} AME={ame:+.4f} pp  se={ase:.4f}  p={me.pvalues[idx]:.3e}  "
            f"OR={np.exp(mod.params['T']):.3f}")

# ------------------------------------------------- secondary: head-to-head
# Randomised contrast between the two campaigns. Secondary to the research question
# (which is vs No E-Mail), so it is NOT part of the Holm family of 6.
log("\n--- SECONDARY head-to-head Mens vs Womens (not in the Holm family)")
h2h = []
for yname, scale, mult in OUTCOMES:
    sub = df[df.segment.isin(["Mens E-Mail", "Womens E-Mail"])].copy()
    sub["T"] = (sub.segment == "Womens E-Mail").astype(int)
    y = sub[yname].to_numpy(float)
    X = sm.add_constant(sub[["T"]].to_numpy(float))
    m = fit_ols(y, X, ["const", "T"])
    b, se = m.params[1], m.bse[1]
    zcrit = stats.norm.ppf(0.975)
    if yname == "spend":
        p_perm, mcse = perm_spend(y, sub["T"].to_numpy(bool), SPEND_PERM, rng)
    else:
        p_perm, mcse = perm_binary(y, sub["T"].to_numpy(bool), BIN_PERM, rng)
    h2h.append({"contrast": "Womens vs Mens", "outcome": yname, "scale": scale,
                "n_treated": int((sub["T"] == 1).sum()), "n_control": int((sub["T"] == 0).sum()),
                "treated_mean": y[sub["T"] == 1].mean() * mult,
                "control_mean": y[sub["T"] == 0].mean() * mult,
                "est": b * mult, "se": se * mult,
                "ci_lo": (b - zcrit * se) * mult, "ci_hi": (b + zcrit * se) * mult,
                "p_raw": 2 * stats.norm.sf(abs(b / se)), "p_perm": p_perm, "p_perm_mcse": mcse,
                "relative_lift_pct": 100 * b / y[sub["T"] == 0].mean()})
    log(f"  {yname:10s} {y[sub['T']==1].mean()*mult:9.4f} vs {y[sub['T']==0].mean()*mult:9.4f}  "
        f"diff={b*mult:+.4f}  CI=[{(b-zcrit*se)*mult:+.4f},{(b+zcrit*se)*mult:+.4f}]  "
        f"p={2*stats.norm.sf(abs(b/se)):.3e}  p_perm={p_perm:.3e}")
pd.DataFrame(h2h).to_csv(RES / "01_headtohead.csv", index=False)

# --------------------------------------------------------------- Holm
primary = pd.DataFrame(rows)
primary["p_holm"] = holm(primary["p_raw"].to_numpy())
primary["df_resid"] = primary["df_resid"].astype(int)
primary["sig_raw"] = primary["p_raw"] < 0.05
primary["sig_holm"] = primary["p_holm"] < 0.05
primary = primary.merge(ancova, on=["contrast", "outcome"], how="left")

order = {"Mens vs No E-Mail": 0, "Womens vs No E-Mail": 1}
outorder = {"visit": 0, "conversion": 1, "spend": 2}
primary["_o"] = primary.contrast.map(order) * 10 + primary.outcome.map(outorder)
primary = primary.sort_values("_o").drop(columns="_o").reset_index(drop=True)

cols = ["contrast", "outcome", "scale", "n_treated", "n_control", "treated_mean", "control_mean",
        "est", "se", "ci_lo", "ci_hi", "p_raw", "p_holm", "sig_raw", "sig_holm",
        "relative_lift_pct", "rel_ci_lo_pct", "rel_ci_hi_pct",
        "est_adj", "se_adj", "ci_lo_adj", "ci_hi_adj", "p_adj_raw",
        "p_perm", "p_perm_mcse", "df_resid", "estimator", "perm_method"]
primary = primary[cols]
primary.to_csv(RES / "01_primary.csv", index=False)
pd.DataFrame(perm_rows).to_csv(RES / "01_permutation.csv", index=False)
pd.DataFrame(logit_rows).to_csv(RES / "01_logit_ame.csv", index=False)

# ------------------------------------------------------- Wilson intervals
wil = []
for a in ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]:
    g = df[df.segment == a]
    for yname in ["visit", "conversion"]:
        k, n = int(g[yname].sum()), len(g)
        lo, hi = wilson(k, n)
        wil.append({"segment": a, "outcome": yname, "k": k, "n": n,
                    "rate_pct": 100 * k / n, "wilson_lo_pct": 100 * lo, "wilson_hi_pct": 100 * hi})
        log(f"  Wilson {a:15s} {yname:10s} {100*k/n:6.3f}% [{100*lo:.3f}, {100*hi:.3f}]")
pd.DataFrame(wil).to_csv(RES / "01_wilson.csv", index=False)

# ------------------------------------- descriptive: conversion given visit
log("\n--- descriptive only: conversion rate conditional on visit (post-treatment conditioning; "
    "NOT a mediation analysis, decisions.md D14)")
cgv = []
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])]
    for a in [t_arm, CTRL]:
        g = sub[sub.segment == a]
        v = g[g.visit == 1]
        cgv.append({"contrast": label, "segment": a, "n": len(g), "n_visit": len(v),
                    "n_conversion_given_visit": int(v.conversion.sum()),
                    "conversion_rate_given_visit_pct": 100 * v.conversion.mean(),
                    "conversion_per_visitor_spend": v.spend.mean()})
        log(f"  {a:15s} conv|visit = {100*v.conversion.mean():5.2f}%  (n_visitors={len(v)})")
pd.DataFrame(cgv).to_csv(RES / "01_conversion_given_visit.csv", index=False)

# --------------------------------------------------------------- power / MDE
log("\n--- minimum detectable effects (80% power, alpha=0.05 two-sided, unadjusted)")
pwr = []
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])]
    n1 = int((sub.segment == t_arm).sum())
    n0 = int((sub.segment == CTRL).sum())
    for yname, scale, mult in OUTCOMES:
        y = sub[yname].to_numpy(float)
        is_t = (sub.segment == t_arm).to_numpy()
        s1, s0 = y[is_t].std(ddof=1), y[~is_t].std(ddof=1)
        se = np.sqrt(s1 ** 2 / n1 + s0 ** 2 / n0)
        mde = (stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) * se
        pwr.append({"contrast": label, "outcome": yname, "n_treated": n1, "n_control": n0,
                    "se_diff": se * mult, "mde_80pct": mde * mult})
        log(f"  {label:22s} {yname:10s} MDE={mde*mult:.4f} ({scale})")
pd.DataFrame(pwr).to_csv(RES / "01_power_mde.csv", index=False)

# ------------------------------------------------------------------ summary
log("\n" + "=" * 78)
log("PRIMARY RESULTS (unadjusted ITT, Holm over 6 tests)")
log("=" * 78)
for _, r in primary.iterrows():
    log(f"{r.contrast:22s} {r.outcome:10s} {r.est:+9.4f} [{r.ci_lo:+.4f},{r.ci_hi:+.4f}] "
        f"p={r.p_raw:.3e} holm={r.p_holm:.3e} adj={r.est_adj:+.4f} p_adj={r.p_adj_raw:.3e}")
log(f"\nwrote {len(primary)} primary estimates")
(LOGS / "01_primary.log").write_text("\n".join(_lines) + "\n")
