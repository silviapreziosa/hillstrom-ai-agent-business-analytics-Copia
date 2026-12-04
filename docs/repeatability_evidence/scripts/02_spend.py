#!/usr/bin/env python3
"""Stage 2 - spending: two-part decomposition, bootstrap CIs, sensitivity analyses.

Input : data/raw/hillstorm_no_indices.csv (read-only)
Output: results/02_two_part.csv, 02_bootstrap.csv, 02_spend_distribution.csv,
        02_sensitivity.csv
Log   : logs/02_spend.log

Decomposition (per contrast):
    d_mean = p1*m1 - p0*m0
    ordering A : (p1-p0)*m1 + p0*(m1-m0)      conversion margin valued at treated basket
    ordering B : (p1-p0)*m0 + p1*(m1-m0)      conversion margin valued at control basket
where p = P(conversion), m = E[spend | conversion] (i.e. mean spend among spenders; in this dataset
spend > 0 <=> conversion = 1, verified in stage 0).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

ZCRIT = stats.norm.ppf(0.975)  # normal-approximation Wald interval, decisions.md D17

SEED = 20261118
BOOT = 10_000
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RES = ROOT / "results"
LOGS = ROOT / "logs"

CTRL = "No E-Mail"
CONTRASTS = [("Mens E-Mail", "Mens vs No E-Mail"), ("Womens E-Mail", "Womens vs No E-Mail")]
_lines = []


def log(m=""):
    print(m)
    _lines.append(str(m))


rng = np.random.default_rng(SEED)


def hc3_diff(y, t):
    """Two-group difference, with HC3 variance computed from its closed form."""
    y1, y0 = y[t == 1], y[t == 0]
    n1, n0 = len(y1), len(y0)
    e1 = y1 - y1.mean()
    e0 = y0 - y0.mean()
    v = (e1 @ e1) / ((1 - 1 / n1) ** 2 * n1 ** 2) + (e0 @ e0) / ((1 - 1 / n0) ** 2 * n0 ** 2)
    return y1.mean() - y0.mean(), np.sqrt(v)


log("=" * 78)
log("STAGE 2 - SPENDING: TWO-PART DECOMPOSITION, BOOTSTRAP, SENSITIVITY")
log("=" * 78)

n_before = sum(1 for _ in open(RAW)) - 1
df = pd.read_csv(RAW)
log(f"rows loaded: {len(df)} (file has {n_before} data rows; no rows dropped)")
log(f"seed={SEED}  bootstrap reps={BOOT}")

# ------------------------------------------------- spend distribution detail
log("\nspend distribution by arm (spenders only):")
dist = []
for a in ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]:
    g = df[df.segment == a]
    s = g.loc[g.spend > 0, "spend"]
    row = {"segment": a, "n": len(g), "n_spenders": len(s),
           "share_spenders_pct": 100 * len(s) / len(g),
           "mean_all": g.spend.mean(), "sd_all": g.spend.std(ddof=1),
           "mean_spenders": s.mean(), "median_spenders": s.median(),
           "p90_spenders": s.quantile(0.90), "p95_spenders": s.quantile(0.95),
           "max": s.max(), "skew_all": stats.skew(g.spend), "kurtosis_all": stats.kurtosis(g.spend)}
    dist.append(row)
    log(f"  {a:15s} spenders={len(s):4d} ({100*len(s)/len(g):.2f}%)  mean_all=${g.spend.mean():.4f} "
        f"mean|spend=${s.mean():.2f} median|spend=${s.median():.2f} max=${s.max():.2f} "
        f"skew={stats.skew(g.spend):.1f}")
df_dist = pd.DataFrame(dist)
df_dist.to_csv(RES / "02_spend_distribution.csv", index=False)

# ------------------------------------------------------------- two-part
log("\ntwo-part decomposition of the per-customer spend effect:")
tp, boot_rows = [], []
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])]
    y = sub.spend.to_numpy(float)
    t = (sub.segment == t_arm).to_numpy(int)
    y1, y0 = y[t == 1], y[t == 0]
    n1, n0 = len(y1), len(y0)
    p1, p0 = (y1 > 0).mean(), (y0 > 0).mean()
    m1, m0 = y1[y1 > 0].mean(), y0[y0 > 0].mean()
    delta = p1 * m1 - p0 * m0

    conv_A, basket_A = (p1 - p0) * m1, p0 * (m1 - m0)
    conv_B, basket_B = (p1 - p0) * m0, p1 * (m1 - m0)
    resid_A = conv_A + basket_A - delta
    resid_B = conv_B + basket_B - delta

    # bootstrap: resample customers within each arm, recompute every component coherently
    bs = np.empty((BOOT, 9))
    for b in range(BOOT):
        i1 = rng.integers(0, n1, n1)
        i0 = rng.integers(0, n0, n0)
        b1, b0 = y1[i1], y0[i0]
        bp1, bp0 = (b1 > 0).mean(), (b0 > 0).mean()
        bm1 = b1[b1 > 0].mean() if (b1 > 0).any() else np.nan
        bm0 = b0[b0 > 0].mean() if (b0 > 0).any() else np.nan
        bs[b] = [bp1 * bm1 - bp0 * bm0, bp1 - bp0, bm1 - bm0,
                 (bp1 - bp0) * bm1, bp0 * (bm1 - bm0),
                 (bp1 - bp0) * bm0, bp1 * (bm1 - bm0),
                 bm1, bm0]

    def ci(col):
        v = bs[:, col]
        v = v[np.isfinite(v)]
        return np.percentile(v, 2.5), np.percentile(v, 97.5)

    names = ["delta_mean_spend", "conv_rate_diff_pp", "basket_diff",
             "marginA_conversion", "marginA_basket", "marginB_conversion", "marginB_basket",
             "mean_spend_spenders_treated", "mean_spend_spenders_control"]
    for i, nm in enumerate(names):
        lo, hi = ci(i)
        boot_rows.append({"contrast": label, "quantity": nm,
                          "boot_mean": bs[:, i].mean(), "boot_sd": bs[:, i].std(ddof=1),
                          "boot_ci_lo": lo, "boot_ci_hi": hi, "reps": BOOT})
        log(f"  boot {nm:28s} mean={bs[:,i].mean():+.5f}  CI=[{lo:+.5f}, {hi:+.5f}]")

    tp.append({
        "contrast": label, "n_treated": n1, "n_control": n0,
        "p1_conv_rate": p1, "p0_conv_rate": p0,
        "m1_mean_spend_spenders": m1, "m0_mean_spend_spenders": m0,
        "delta_mean_spend": delta,
        "Ai_conversion_margin": conv_A, "Aii_basket_margin": basket_A,
        "A_identity_residual": resid_A,
        "Bi_conversion_margin": conv_B, "Bii_basket_margin": basket_B,
        "B_identity_residual": resid_B,
        "shareA_conversion_pct": 100 * conv_A / delta,
        "shareA_basket_pct": 100 * basket_A / delta,
        "shareB_conversion_pct": 100 * conv_B / delta,
        "shareB_basket_pct": 100 * basket_B / delta,
    })
    log(f"  {label:22s} delta=${delta:+.4f}/customer = "
        f"conversion margin ${conv_A:+.4f} + basket margin ${basket_A:+.4f} (ordering A, "
        f"residual {resid_A:.2e})")
    log(f"  {'':22s}                        = "
        f"conversion margin ${conv_B:+.4f} + basket margin ${basket_B:+.4f} (ordering B, "
        f"residual {resid_B:.2e})")
    log(f"  {'':22s} p1={p1:.5f} p0={p0:.5f}  m1=${m1:.2f} m0=${m0:.2f}  "
        f"conversion margin = {100*conv_A/delta:.1f}% of the total (ordering A)")

tp_df = pd.DataFrame(tp)
tp_df.to_csv(RES / "02_two_part.csv", index=False)
pd.DataFrame(boot_rows).to_csv(RES / "02_bootstrap.csv", index=False)

# --------------------------------------------------------- spend among spenders
log("\nmean spend among spenders, difference (SECONDARY, conditions on a post-treatment outcome):")
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])]
    s1 = sub.loc[(sub.segment == t_arm) & (sub.spend > 0), "spend"]
    s0 = sub.loc[(sub.segment == CTRL) & (sub.spend > 0), "spend"]
    d = s1.mean() - s0.mean()
    se = np.sqrt(s1.var(ddof=1) / len(s1) + s0.var(ddof=1) / len(s0))
    log(f"  {label:22s} n1={len(s1)} n0={len(s0)} ${s1.mean():.2f} vs ${s0.mean():.2f} "
        f"diff=${d:+.2f} se=${se:.2f} p={2*stats.norm.sf(abs(d/se)):.3f}")

# ----------------------------------------------------------- sensitivity work
log("\n" + "-" * 78)
log("SENSITIVITY ANALYSES")
log("-" * 78)
sens = []


def record(name, detail, data, outcome, t_arm, y):
    sub = data[data.segment.isin([t_arm, CTRL])]
    yy = sub[outcome].to_numpy(float)
    tt = (sub.segment == t_arm).to_numpy(int)
    est, se = hc3_diff(yy, tt)
    sens.append({"analysis": name, "detail": detail, "outcome": outcome,
                 "contrast": f"{t_arm} vs {CTRL}", "n_used": len(sub),
                 "est": est, "se": se,
                 "ci_lo": est - ZCRIT * se, "ci_hi": est + ZCRIT * se,
                 "p": 2 * stats.norm.sf(abs(est / se))})


# 1 baseline
for t_arm, label in CONTRASTS:
    for oc in ["visit", "conversion", "spend"]:
        record("baseline", "all 64,000 rows, no modification", df, oc, t_arm, None)
log(f"  baseline: n=64,000 rows, nothing dropped")

# 2 winsorise spend at p95 among spenders
cap = df.loc[df.spend > 0, "spend"].quantile(0.95)
w = df.copy()
n_mod = int((w.spend > cap).sum())
w.loc[w.spend > cap, "spend"] = cap
log(f"  winsorised spend at ${cap:.2f} (p95 among spenders): "
    f"n_before={len(w)} -> n_after={len(w)} (rows retained), {n_mod} values capped")
for t_arm, label in CONTRASTS:
    record("winsorised_p95_spenders", f"spend capped at ${cap:.2f}; {n_mod} values modified",
           w, "spend", t_arm, None)

# 3 drop the 12 observations at the apparent $499 cap
cap_rows = df[df.spend == 499.0]
c = df[df.spend != 499.0].copy()
log(f"  drop observations at exactly $499.00: n_before={len(df)} -> n_after={len(c)} "
    f"({len(df)-len(c)} rows dropped; reason: suspected top-coding, decisions.md D13)")
log(f"    dropped rows by arm: " + ", ".join(f"{a}={int((cap_rows.segment==a).sum())}"
                                              for a in ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]))
for t_arm, label in CONTRASTS:
    record("drop_499_cap", f"12 rows at $499.00 removed", c, "spend", t_arm, None)

# 4 deduplicate exact duplicate records (keep first)
d = df.drop_duplicates(keep="first").copy()
log(f"  deduplicate exact records (keep first): n_before={len(df)} -> n_after={len(d)} "
    f"({len(df)-len(d)} rows dropped; reason: sensitivity only, duplicates retained in primary per D12)")
for t_arm, label in CONTRASTS:
    for oc in ["visit", "conversion", "spend"]:
        record("deduplicated", "exact duplicates removed, one kept", d, oc, t_arm, None)

sens_df = pd.DataFrame(sens)
sens_df["p_rel_change_vs_baseline_pct"] = np.nan
for (oc, cn), g in sens_df.groupby(["outcome", "contrast"]):
    base = g.loc[g.analysis == "baseline", "est"].iloc[0]
    sens_df.loc[g.index, "pct_change_vs_baseline"] = 100 * (g["est"] - base) / abs(base)
sens_df.to_csv(RES / "02_sensitivity.csv", index=False)

log("\n  sensitivity summary (estimate; % change vs baseline):")
for _, r in sens_df.iterrows():
    log(f"    {r.analysis:22s} {r.contrast:22s} {r.outcome:10s} {r.est:+.4f} "
        f"({r.pct_change_vs_baseline:+.1f}%)  p={r.p:.3e}")

# ----------------------------------------- collinearity check: history vs segment
log("\n  collinearity check: history continuous vs history_segment categorical (adjusted spend model)")
for t_arm, label in CONTRASTS:
    sub = df[df.segment.isin([t_arm, CTRL])].copy()
    sub["T"] = (sub.segment == t_arm).astype(int)
    a = smf.ols("spend ~ T + recency + history + newbie + mens + womens + C(zip_code) + C(channel)",
                data=sub).fit(cov_type="HC3")
    b = smf.ols("spend ~ T + recency + C(history_segment) + newbie + mens + womens + C(zip_code) + C(channel)",
                data=sub).fit(cov_type="HC3")
    log(f"    {label:22s} history-continuous T={a.params['T']:+.4f} (p={a.pvalues['T']:.3e}) | "
        f"history_segment-categorical T={b.params['T']:+.4f} (p={b.pvalues['T']:.3e})")

# ------------------------------------------------------------------ design effect
log("\n  design-effect note: identical-record collisions (11.9% of rows) cannot bias a randomised "
    "comparison, because they are spread evenly across arms (see 00_duplicates.csv).")

(LOGS / "02_spend.log").write_text("\n".join(_lines) + "\n")
log("\nwrote results/02_two_part.csv, 02_bootstrap.csv, 02_sensitivity.csv, 02_spend_distribution.csv")
