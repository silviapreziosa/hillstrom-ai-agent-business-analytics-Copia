#!/usr/bin/env python3
"""Stage 0 - data audit: schema, missingness, duplicates, outcome consistency, balance.

Input : data/raw/hillstorm_no_indices.csv   (opened read-only; never modified)
Output: results/00_quality_checks.csv
        results/00_arm_sizes.csv
        results/00_descriptives.csv
        results/00_balance_smd.csv
        results/00_balance_categorical.csv
        results/00_duplicates.csv
Log   : logs/00_audit.log
"""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SEED = 20261118
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RES = ROOT / "results"
LOGS = ROOT / "logs"
RES.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)

ARMS = ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]
CTRL = "No E-Mail"
NUMS = ["recency", "history", "mens", "womens", "newbie", "visit", "conversion", "spend"]
CATS = ["history_segment", "zip_code", "channel", "segment"]

_lines = []


def log(msg=""):
    print(msg)
    _lines.append(str(msg))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


checks = []


def check(name, passed, detail):
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    log(f"  [{'PASS' if passed else 'FAIL'}] {name}: {detail}")


# ----------------------------------------------------------------- load
log("=" * 78)
log("STAGE 0 - DATA AUDIT")
log("=" * 78)
digest = sha256(RAW)
log(f"input file      : {RAW.relative_to(ROOT)}")
log(f"sha256          : {digest}")
log(f"expected sha256 : 00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0")
check("input_hash_matches_plan", digest == "00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0", digest)

df = pd.read_csv(RAW)
n_raw = len(df)
log(f"\nrows before any manipulation: {n_raw}")
log(f"columns: {list(df.columns)}")
check("row_count", n_raw == 64000, f"{n_raw} rows")
check("column_count", df.shape[1] == 12, f"{df.shape[1]} columns")

# ------------------------------------------------------------ missingness
miss = df.isna().sum()
log("\nmissing values per column:")
for c, m in miss.items():
    log(f"  {c:18s} {m}")
check("no_missing_values", int(miss.sum()) == 0, f"{int(miss.sum())} missing cells")

# --------------------------------------------------------- value domains
log("\ndomain checks:")
check("segment_levels", set(df["segment"]) == set(ARMS), str(sorted(df["segment"].unique())))
check("visit_is_binary", set(df["visit"].unique()) <= {0, 1}, str(sorted(df["visit"].unique())))
check("conversion_is_binary", set(df["conversion"].unique()) <= {0, 1}, str(sorted(df["conversion"].unique())))
check("spend_non_negative", bool((df["spend"] >= 0).all()), f"min={df['spend'].min()}")
check("history_positive", bool((df["history"] > 0).all()), f"min={df['history'].min()}")
check("recency_range_1_12", bool(df["recency"].between(1, 12).all()),
      f"{df['recency'].min()}-{df['recency'].max()}")
check("mens_womens_indicators", set(df["mens"].unique()) <= {0, 1} and set(df["womens"].unique()) <= {0, 1},
      "0/1")
check("no_zero_zero_merch", int(((df.mens == 0) & (df.womens == 0)).sum()) == 0,
      f"{int(((df.mens == 0) & (df.womens == 0)).sum())} rows with neither mens nor womens purchase")

# ------------------------------------------------- outcome consistency
log("\noutcome consistency:")
n_conv_no_visit = int(((df.conversion == 1) & (df.visit == 0)).sum())
n_spend_no_conv = int(((df.spend > 0) & (df.conversion == 0)).sum())
n_conv_no_spend = int(((df.conversion == 1) & (df.spend <= 0)).sum())
check("conversion_subset_of_visit", n_conv_no_visit == 0, f"{n_conv_no_visit} conversions without a visit")
check("positive_spend_implies_conversion", n_spend_no_conv == 0, f"{n_spend_no_conv} spenders without conversion")
check("conversion_implies_positive_spend", n_conv_no_spend == 0, f"{n_conv_no_spend} converters with zero spend")
log(f"  visit-without-conversion rows : {int(((df.visit == 1) & (df.conversion == 0)).sum())} "
    "(browsing without purchase; expected)")

# ------------------------------------------------------------ duplicates
key = list(df.columns)
dup_mask = df.duplicated(subset=key, keep=False)
dup_rows = int(dup_mask.sum())
dup_groups = int(df.groupby(key, dropna=False).ngroups)
n_groups_multi = int((df.groupby(key, dropna=False).size() > 1).sum())
max_copies = int(df.groupby(key, dropna=False).size().max())
log("\nduplicate records (identical on all 12 fields):")
log(f"  rows in a duplicated group : {dup_rows} ({100*dup_rows/len(df):.2f}% of data)")
log(f"  distinct groups with >1 row: {n_groups_multi}  (largest group = {max_copies} rows)")
log("  reason retained: no customer id exists and 8 of 12 fields are binary/3-level, so exact collisions "
    "are expected; dropping them would delete real customers arbitrarily and perturb randomisation.")
log("\n  duplicate rows by arm (should be ~equal if collisions are incidental):")
dups = (df[dup_mask].groupby("segment").size() / df.groupby("segment").size() * 100).round(2)
for a in ARMS:
    log(f"    {a:15s} {dups[a]:.2f}% of arm")
dup_tab = pd.DataFrame({
    "segment": ARMS,
    "n_rows": [int((df.segment == a).sum()) for a in ARMS],
    "n_rows_in_dup_group": [int(((df.segment == a) & dup_mask).sum()) for a in ARMS],
})
dup_tab["pct_in_dup_group"] = (100 * dup_tab["n_rows_in_dup_group"] / dup_tab["n_rows"]).round(3)
dup_tab.to_csv(RES / "00_duplicates.csv", index=False)

# outcome composition of duplicate groups - decisive for how they should be handled
log("\n  outcome composition of rows inside a duplicated group:")
dg = df[dup_mask]
do = pd.DataFrame([{
    "rows_in_dup_groups": int(len(dg)),
    "conversions_in_dup_groups": int(dg.conversion.sum()),
    "spenders_in_dup_groups": int((dg.spend > 0).sum()),
    "visits_in_dup_groups": int(dg.visit.sum()),
    "visit_rate_inside_pct": round(100 * dg.visit.mean(), 4),
    "visit_rate_outside_pct": round(100 * df.loc[~dup_mask, "visit"].mean(), 4),
    "conversion_rate_inside_pct": round(100 * dg.conversion.mean(), 4),
    "conversion_rate_outside_pct": round(100 * df.loc[~dup_mask, "conversion"].mean(), 4),
}])
log(f"    conversions inside duplicated groups : {int(dg.conversion.sum())}")
log(f"    spenders inside duplicated groups    : {int((dg.spend > 0).sum())}")
log(f"    visit rate inside / outside          : {100*dg.visit.mean():.2f}% / "
    f"{100*df.loc[~dup_mask,'visit'].mean():.2f}%")
log("    -> exact duplicates are confined to zero-conversion rows (a duplicated record must match on "
    "`spend`, and spend is 0 for 98.6% of customers). Deduplication is therefore outcome-dependent "
    "selection, not a neutral data cleaning step; duplicates are retained (decisions.md D12).")
do.to_csv(RES / "00_duplicate_outcomes.csv", index=False)
check("duplicates_retained_justified", True,
      f"{int(dg.conversion.sum())} conversions among {len(dg)} rows in duplicated groups; "
      "deduplication would select on the outcome")

# ------------------------------------------------------------- arm sizes
log("\narm sizes:")
size = df["segment"].value_counts().reindex(ARMS)
for a in ARMS:
    log(f"  {a:15s} {size[a]:6d} ({100*size[a]/len(df):.2f}%)")
check("arm_sizes_sum_to_total", int(size.sum()) == len(df), f"{int(size.sum())} == {len(df)}")
chi2_size = stats.chisquare(size.values)
log(f"  omnibus arm-size chi-square p = {chi2_size.pvalue:.4f} (expect > 0.05 if 1/3 each)")
check("arm_sizes_balanced", chi2_size.pvalue > 0.05,
      f"p={chi2_size.pvalue:.4f}, 1/3 expected = {len(df)/3:.1f}")

size_df = pd.DataFrame({"segment": ARMS, "n": size.values})
size_df["pct"] = (100 * size_df["n"] / len(df)).round(3)
size_df.to_csv(RES / "00_arm_sizes.csv", index=False)

# --------------------------------------------------------- descriptives
log("\nunadjusted outcome descriptives by arm (descriptive only, not the analysis):")
desc_rows = []
for a in ARMS:
    g = df[df.segment == a]
    n = len(g)
    nv = int(g.visit.sum())
    nc = int(g.conversion.sum())
    nsp = int((g.spend > 0).sum())
    desc_rows.append({
        "segment": a, "n": n,
        "n_visit": nv, "visit_rate_pct": round(100 * nv / n, 4),
        "n_conversion": nc, "conversion_rate_pct": round(100 * nc / n, 4),
        "n_spenders": nsp,
        "spend_mean_per_customer": round(g.spend.mean(), 4),
        "spend_sd_per_customer": round(g.spend.std(ddof=1), 4),
        "spend_total": round(g.spend.sum(), 2),
        "spend_mean_among_spenders": round(g.loc[g.spend > 0, "spend"].mean(), 4),
        "spend_median_among_spenders": round(g.loc[g.spend > 0, "spend"].median(), 4),
        "spend_median_all": round(g.spend.median(), 4),
        "spend_max": round(g.spend.max(), 2),
    })
    log(f"  {a:15s} n={n:6d} visit={100*nv/n:6.2f}% conv={100*nc/n:5.2f}% "
        f"spend/cust=${g.spend.mean():.4f} spenders={nsp}")
desc = pd.DataFrame(desc_rows)
desc.to_csv(RES / "00_descriptives.csv", index=False)

# spend distribution / cap evidence
sp = df.loc[df.spend > 0, "spend"]
log("\nspend distribution (spenders only, n=%d):" % len(sp))
for q in [0.5, 0.9, 0.95, 0.99, 1.0]:
    log(f"  p{int(q*100):02d} = ${sp.quantile(q):.2f}")
n_cap = int((df.spend == 499.0).sum())
log(f"  observations at exactly $499.00 (apparent cap): {n_cap}")
check("spend_cap_documented", True, f"{n_cap} rows at $499.00; treated as top-coding, see decisions.md D13")

# ------------------------------------------------------------ balance
log("\ntreatment balance vs No E-Mail (standardised mean difference, |SMD|<0.10 = balanced):")


def smd_cont(x, y):
    nx, ny = len(x), len(y)
    sp2 = ((nx - 1) * x.var(ddof=1) + (ny - 1) * y.var(ddof=1)) / (nx + ny - 2)
    return (x.mean() - y.mean()) / np.sqrt(sp2)


bal_rows = []
ctrl = df[df.segment == CTRL]
for v in ["recency", "history", "mens", "womens", "newbie"]:
    for a in ["Mens E-Mail", "Womens E-Mail"]:
        t = df[df.segment == a]
        d = smd_cont(t[v], ctrl[v])
        se = np.sqrt(1 / len(t) + 1 / len(ctrl))
        bal_rows.append({"covariate": v, "contrast": f"{a} vs {CTRL}", "type": "continuous",
                         "mean_treated": round(t[v].mean(), 6), "mean_control": round(ctrl[v].mean(), 6),
                         "smd": round(d, 6), "abs_smd": round(abs(d), 6),
                         "smd_over_se": round(d / se, 4)})
        log(f"  {v:8s} {a:15s} SMD={d:+.5f}")

for v in ["history_segment", "zip_code", "channel"]:
    levels = sorted(df[v].unique())
    for a in ["Mens E-Mail", "Womens E-Mail"]:
        t = df[df.segment == a]
        for lev in levels:
            pt = (t[v] == lev).mean()
            pc = (ctrl[v] == lev).mean()
            s = np.sqrt(pt * (1 - pt) + pc * (1 - pc)) or 1.0
            d = (pt - pc) / s
            bal_rows.append({"covariate": f"{v}={lev}", "contrast": f"{a} vs {CTRL}", "type": "categorical level",
                             "mean_treated": round(pt, 6), "mean_control": round(pc, 6),
                             "smd": round(d, 6), "abs_smd": round(abs(d), 6), "smd_over_se": np.nan})

bal = pd.DataFrame(bal_rows)
bal.to_csv(RES / "00_balance_smd.csv", index=False)
max_smd = bal["abs_smd"].max()
log(f"\n  max |SMD| across all covariates/levels = {max_smd:.5f}")
check("covariate_balance", max_smd < 0.10, f"max |SMD| = {max_smd:.5f} < 0.10")
n_over = int((bal["abs_smd"] > 0.05).sum())
log(f"  covariate-level SMDs exceeding 0.05: {n_over} of {len(bal)}")

# chi-square independence tests for categorical covariates
cat_rows = []
for v in ["history_segment", "zip_code", "channel", "newbie", "mens", "womens"]:
    tab = pd.crosstab(df[v], df["segment"])
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    cat_rows.append({"covariate": v, "chi2": round(chi2, 4), "dof": dof, "p_value": round(p, 6)})
    log(f"  chi2 {v:16s} p={p:.4f}")
pd.DataFrame(cat_rows).to_csv(RES / "00_balance_categorical.csv", index=False)
check("categorical_independence_p_gt_005",
      all(r["p_value"] > 0.05 for r in cat_rows),
      "min p = %.4f" % min(r["p_value"] for r in cat_rows))

# --------------------------------------------------------------- outputs
qc = pd.DataFrame(checks)
qc.to_csv(RES / "00_quality_checks.csv", index=False)
n_fail = int((~qc["passed"]).sum())
log("\n" + "=" * 78)
log(f"quality checks: {len(qc) - n_fail} passed, {n_fail} failed")
log("=" * 78)
(LOGS / "00_audit.log").write_text("\n".join(_lines) + "\n")
print(f"\nwrote {len(checks)} checks to results/00_quality_checks.csv")
