#!/usr/bin/env python3
"""Stage 3 - exploratory heterogeneity (hypothesis-generating only).

For each pre-specified split S, contrast C and outcome Y:
  * interaction test  : H0: no effect modification  (Wald test on the T x S terms, HC3)
  * subgroup effects  : effect of T within each level of S, with HC3 SE
Multiplicity: Benjamini-Hochberg FDR (5%) across all interaction tests.
Nothing here is confirmatory; the study was not powered for subgroups.

Input : data/raw/hillstorm_no_indices.csv (read-only)
Output: results/03_heterogeneity.csv, 03_interaction_tests.csv
Log   : logs/03_heterogeneity.log
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

SEED = 20261118
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RES = ROOT / "results"
LOGS = ROOT / "logs"
CTRL = "No E-Mail"
CONTRASTS = [("Mens E-Mail", "Mens vs No E-Mail"), ("Womens E-Mail", "Womens vs No E-Mail")]
OUTCOMES = [("visit", 100.0), ("conversion", 100.0), ("spend", 1.0)]
SPLITS = ["history_segment", "channel", "newbie", "mens", "womens", "zip_code", "recency_group"]

_lines = []


def log(m=""):
    print(m)
    _lines.append(str(m))


def bh(p):
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 1.0
    for i in reversed(range(m)):
        idx = order[i]
        running = min(running, p[idx] * m / (i + 1))
        adj[idx] = running
    return adj


df = pd.read_csv(RAW)
df["recency_group"] = np.where(df.recency <= 6, "recency_1-6", "recency_7-12")
log("=" * 78)
log("STAGE 3 - EXPLORATORY HETEROGENEITY")
log("=" * 78)
log(f"rows: {len(df)} (no drops). Splits: {', '.join(SPLITS)}")
log(f"recency_group: 1-6 vs 7-12 (median split at recency 6/7)")
log(f"design: {len(SPLITS)} splits x {len(CONTRASTS)} contrasts x {len(OUTCOMES)} outcomes "
    f"= {len(SPLITS)*len(CONTRASTS)*len(OUTCOMES)} interaction tests, BH-FDR at 5%")
log("status: EXPLORATORY. Not powered for subgroups; results are hypothesis-generating only.")

inter, sub_rows = [], []
for split in SPLITS:
    levels = sorted(df[split].unique(), key=lambda v: (isinstance(v, str), v))
    log(f"\n--- split: {split} (levels: {levels})")
    for t_arm, label in CONTRASTS:
        sub = df[df.segment.isin([t_arm, CTRL])].copy()
        sub["T"] = (sub.segment == t_arm).astype(int)
        for yname, mult in OUTCOMES:
            mod = smf.ols(f"{yname} ~ T * C({split})", data=sub).fit(cov_type="HC3")
            inames = [n for n in mod.params.index if n.startswith("T:")]
            R = np.zeros((len(inames), len(mod.params)))
            for i, nm in enumerate(inames):
                R[i, list(mod.params.index).index(nm)] = 1.0
            wt = mod.wald_test(R, use_f=True, scalar=True)
            inter.append({"split": split, "contrast": label, "outcome": yname,
                          "n": int(mod.nobs), "n_interaction_terms": len(inames),
                          "wald_F": float(wt.statistic), "p_interaction": float(wt.pvalue),
                          "df_num": len(inames), "df_denom": float(mod.df_resid)})
            for lev in levels:
                g = sub[sub[split] == lev]
                if g["T"].nunique() < 2 or len(g) < 100:
                    continue
                m2 = smf.ols(f"{yname} ~ T", data=g).fit(cov_type="HC3")
                b, se = m2.params["T"], m2.bse["T"]
                sub_rows.append({"split": split, "level": str(lev), "contrast": label,
                                 "outcome": yname, "n": len(g),
                                 "n_treated": int((g["T"] == 1).sum()),
                                 "n_control": int((g["T"] == 0).sum()),
                                 "est": b * mult, "se": se * mult,
                                 "ci_lo": (b - 1.96 * se) * mult,
                                 "ci_hi": (b + 1.96 * se) * mult,
                                 "p": m2.pvalues["T"]})
            log(f"  {label:22s} {yname:10s} interaction F={float(wt.statistic):7.3f} "
                f"p={float(wt.pvalue):.4f}")

inter_df = pd.DataFrame(inter)
inter_df["p_interaction_bh"] = bh(inter_df["p_interaction"].to_numpy())
inter_df["significant_bh"] = inter_df["p_interaction_bh"] < 0.05
inter_df.to_csv(RES / "03_interaction_tests.csv", index=False)

sub_df = pd.DataFrame(sub_rows)
sub_df = sub_df.merge(inter_df[["split", "contrast", "outcome", "p_interaction", "p_interaction_bh"]],
                      on=["split", "contrast", "outcome"], how="left")
sub_df.to_csv(RES / "03_heterogeneity.csv", index=False)

log("\n" + "=" * 78)
log(f"interaction tests surviving BH-FDR 5%: {int(inter_df.significant_bh.sum())} of {len(inter_df)}")
sig = inter_df[inter_df.significant_bh].sort_values("p_interaction_bh")
for _, r in sig.iterrows():
    log(f"  {r.split:16s} {r.contrast:22s} {r.outcome:10s} p={r.p_interaction:.3e} "
        f"bh={r.p_interaction_bh:.3e}")
if len(sig) == 0:
    log("  none")
log("\nNOTE: a BH-significant interaction is still exploratory: 42 tests, low power per cell, and no "
    "pre-registered hypothesis for any specific cell. No subgroup result is promoted to a headline claim.")
(LOGS / "03_heterogeneity.log").write_text("\n".join(_lines) + "\n")
log("\nwrote results/03_interaction_tests.csv, results/03_heterogeneity.csv")
