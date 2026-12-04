"""Exploratory Mens-vs-Womens contrast (plan.md exploratory set; not confirmatory).

Added 2026-12-04 during the pre-submission review. Not part of the Holm family.
Nominal p-values only.

Inputs: results/analysis/funnel_descriptive.csv (arm sizes, visitor and
        converter counts produced by src/06_balance_and_robustness.py) for
        visit and conversion; data/raw/hillstorm_no_indices.csv (read-only)
        for spend, because per-arm spend variances are not stored in results/.
Output: results/analysis/exploratory_head_to_head.csv

Methods are the same as the primary contrasts in src/05: difference in
proportions with unpooled SE, Wald 95% CI and two-sided normal p-value for
visit and conversion; Welch t-test and Welch 95% CI for spend (USD per
randomized customer). If the raw CSV is absent, execution stops before
writing any output, preserving the existing results file.
"""

import csv
import math
from pathlib import Path

import hashlib

from scipy.stats import norm, t, ttest_ind

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "analysis" / "funnel_descriptive.csv"
OUT = ROOT / "results" / "analysis" / "exploratory_head_to_head.csv"
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RAW_SHA = "00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0"
Z = 1.959963984540054

if not RAW.is_file():
    raise SystemExit("[error] Raw CSV missing; existing results left unchanged.")

with open(SRC, newline="") as f:
    rows = {r["arm"]: r for r in csv.DictReader(f)}

treat, ref = rows["Mens E-Mail"], rows["Womens E-Mail"]
n1, n0 = int(treat["n"]), int(ref["n"])

out = []
for outcome, col in [("visit", "n_visit"), ("conversion", "n_converted")]:
    x1, x0 = int(treat[col]), int(ref[col])
    p1, p0 = x1 / n1, x0 / n0
    d = p1 - p0
    se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    p = 2 * norm.sf(abs(d / se))
    out.append({
        "pair": "Mens E-Mail minus Womens E-Mail",
        "outcome": outcome,
        "status": "exploratory (nominal p; not in Holm family)",
        "n_mens": n1, "n_womens": n0, "count_mens": x1, "count_womens": x0,
        "estimate_probability": d, "estimate_pp": 100 * d,
        "se_pp": 100 * se,
        "ci_lo_pp": 100 * (d - Z * se), "ci_hi_pp": 100 * (d + Z * se),
        "nominal_p": p,
    })
    print(f"[rows] {outcome}: n_mens={n1}, n_womens={n0}; no rows dropped")

digest = hashlib.sha256(RAW.read_bytes()).hexdigest()
assert digest == RAW_SHA, f"raw data SHA-256 mismatch: {digest}"
spend = {"Mens E-Mail": [], "Womens E-Mail": []}
n_read = 0
with open(RAW, newline="") as f:
    for r in csv.DictReader(f):
        n_read += 1
        if r["segment"] in spend:
            spend[r["segment"]].append(float(r["spend"]))
print(f"[rows] spend: read {n_read} rows; kept the two compared arms "
      f"(Mens {len(spend['Mens E-Mail'])}, Womens {len(spend['Womens E-Mail'])}); "
      f"No E-Mail rows not used in this contrast")
y1, y0 = spend["Mens E-Mail"], spend["Womens E-Mail"]
assert len(y1) == n1 and len(y0) == n0
m1, m0 = sum(y1) / n1, sum(y0) / n0
v1 = sum((y - m1) ** 2 for y in y1) / (n1 - 1)
v0 = sum((y - m0) ** 2 for y in y0) / (n0 - 1)
se = math.sqrt(v1 / n1 + v0 / n0)
df = (v1 / n1 + v0 / n0) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1))
d = m1 - m0
p = 2 * t.sf(abs(d / se), df)
p_scipy = ttest_ind(y1, y0, equal_var=False).pvalue
assert abs(p - p_scipy) < 1e-9, "manual Welch p differs from scipy"
tc = t.ppf(0.975, df)
out.append({
    "pair": "Mens E-Mail minus Womens E-Mail", "outcome": "spend",
    "status": "exploratory (nominal p; not in Holm family)",
    "n_mens": n1, "n_womens": n0, "count_mens": "", "count_womens": "",
    "estimate_probability": "", "estimate_pp": "", "se_pp": "",
    "ci_lo_pp": "", "ci_hi_pp": "", "nominal_p": p,
    "estimate_usd": d, "se_usd": se, "welch_df": df,
    "ci_lo_usd": d - tc * se, "ci_hi_usd": d + tc * se,
})

fields = list(out[0].keys())
for extra in ["estimate_usd", "se_usd", "welch_df", "ci_lo_usd", "ci_hi_usd"]:
    if extra not in fields:
        fields.append(extra)

with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, restval="")
    w.writeheader()
    w.writerows(out)

for r in out:
    if r["outcome"] == "spend":
        print(f"spend: {r['estimate_usd']:+.6f} USD "
              f"[{r['ci_lo_usd']:+.6f}, {r['ci_hi_usd']:+.6f}], nominal p={r['nominal_p']:.3g}")
    else:
        print(f"{r['outcome']}: {r['estimate_pp']:+.4f} pp "
              f"[{r['ci_lo_pp']:+.4f}, {r['ci_hi_pp']:+.4f}], nominal p={r['nominal_p']:.3g}")
print(f"wrote {OUT.relative_to(ROOT)}")
