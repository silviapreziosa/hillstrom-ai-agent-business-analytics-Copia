#!/usr/bin/env python3
"""Stage 4 - business translation of the primary estimates.

Reads the estimates from results/01_primary.csv and results/01_headtohead.csv (never re-estimates),
so every business number in the report traces back to those files.

Input : results/01_primary.csv, results/01_headtohead.csv
Output: results/04_business.csv, results/figures/04_forest_primary.png,
        results/figures/04_rates_by_arm.png
Log   : logs/04_business.log
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = RES / "figures"
LOGS = ROOT / "logs"
FIG.mkdir(exist_ok=True)

_lines = []


def log(m=""):
    print(m)
    _lines.append(str(m))


prim = pd.read_csv(RES / "01_primary.csv")
h2h = pd.read_csv(RES / "01_headtohead.csv")

log("=" * 78)
log("STAGE 4 - BUSINESS TRANSLATION")
log("=" * 78)
log("source of every number below: results/01_primary.csv (script 01_primary.py) and")
log("results/01_headtohead.csv. No estimate is recomputed here.")
log("\ncampaign cost is NOT in the dataset, so return on investment cannot be computed. What can be")
log("computed is gross revenue per e-mail sent, which is the breakeven unit cost before any margin.")

rows = []


def add(metric, outcome, per, contrast, est, lo, hi, src):
    """Scale an estimate to a business quantity. `est` is in the outcome's native unit
    (pp for visit/conversion, $/customer for spend)."""
    if outcome in ("visit", "conversion"):
        mult = per / 100 if per > 1 else 1.0
        unit = "count" if per > 1 else "pp"
    else:
        mult = float(per)
        unit = "$"
    rows.append({"metric": metric, "outcome": outcome, "per_customers": per, "unit": unit,
                 "est_multiplier": mult, "contrast": contrast,
                 "point": est * mult, "lo": lo * mult, "hi": hi * mult, "source_file": src})


for _, r in prim.iterrows():
    unit = "pp" if r.outcome in ("visit", "conversion") else "$/customer"
    if r.outcome == "visit":
        add("incremental visits per 100,000 targeted", "visit", 100_000, r.contrast,
            r.est, r.ci_lo, r.ci_hi, "01_primary.csv")
    if r.outcome == "conversion":
        add("incremental orders per 100,000 targeted", "conversion", 100_000, r.contrast,
            r.est, r.ci_lo, r.ci_hi, "01_primary.csv")
    if r.outcome == "spend":
        add("incremental revenue per 100,000 targeted", "spend", 100_000, r.contrast,
            r.est, r.ci_lo, r.ci_hi, "01_primary.csv")
        add("gross revenue per e-mail sent (= breakeven unit cost)", "spend", 1, r.contrast,
            r.est, r.ci_lo, r.ci_hi, "01_primary.csv")
        add("incremental revenue per 1,000,000 targeted", "spend", 1_000_000, r.contrast,
            r.est, r.ci_lo, r.ci_hi, "01_primary.csv")
    add(f"{r.outcome}: effect per customer ({unit})", r.outcome, 1, r.contrast,
        r.est, r.ci_lo, r.ci_hi, "01_primary.csv")

# head-to-head: opportunity cost of sending the weaker campaign
for _, r in h2h.iterrows():
    if r.outcome == "spend":
        add("revenue forgone per 100,000 by sending Women's instead of Men's", "spend", 100_000,
            "Womens vs Mens", r.est, r.ci_lo, r.ci_hi, "01_headtohead.csv")
    if r.outcome == "visit":
        add("visits forgone per 100,000 by sending Women's instead of Men's", "visit", 100_000,
            "Womens vs Mens", r.est, r.ci_lo, r.ci_hi, "01_headtohead.csv")
    if r.outcome == "conversion":
        add("orders forgone per 100,000 by sending Women's instead of Men's", "conversion", 100_000,
            "Womens vs Mens", r.est, r.ci_lo, r.ci_hi, "01_headtohead.csv")

biz = pd.DataFrame(rows)
biz.to_csv(RES / "04_business.csv", index=False)

for _, r in biz.iterrows():
    log(f"  {r.contrast:22s} {r.metric:62s} {r.point:+12.2f} [{r.lo:+.2f}, {r.hi:+.2f}]")

# ---------------------------------------------------------------- figures
log("\nfigures:")
labels = {"visit": "Website visit (pp)", "conversion": "Conversion (pp)", "spend": "Spend ($/customer)"}
colors = {"Mens vs No E-Mail": "#1f4e79", "Womens vs No E-Mail": "#a0483c"}

fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
for ax, oc in zip(axes, ["visit", "conversion", "spend"]):
    d = prim[prim.outcome == oc].reset_index(drop=True)
    ypos = np.arange(len(d))[::-1]
    for i, (_, r) in enumerate(d.iterrows()):
        ax.errorbar(r.est, ypos[i], xerr=[[r.est - r.ci_lo], [r.ci_hi - r.est]],
                    fmt="o", color=colors[r.contrast], capsize=4, lw=1.6, ms=6)
    ax.axvline(0, color="grey", lw=0.8, ls="--")
    ax.set_yticks(ypos)
    ax.set_yticklabels(["Men's", "Women's"] if len(d) == 2 else [""])
    ax.set_title(labels[oc], fontsize=10)
    ax.set_xlabel("effect vs No E-Mail (95% CI)", fontsize=8)
    ax.tick_params(labelsize=8)
fig.suptitle("ITT effects of e-mail assignment vs No E-Mail (unadjusted, HC3)", fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "04_forest_primary.png", dpi=170)
plt.close(fig)
log(f"  results/figures/04_forest_primary.png")

desc = pd.read_csv(RES / "00_descriptives.csv")
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
x = np.arange(3)
for ax, (col, title) in zip(axes, [("visit_rate_pct", "Website visit rate (%)"),
                                   ("conversion_rate_pct", "Conversion rate (%)")]):
    vals = desc[col].to_numpy()
    bars = ax.bar(x, vals, color=["#1f4e79", "#a0483c", "#7f7f7f"])
    ax.set_xticks(x)
    ax.set_xticklabels(["Men's", "Women's", "No E-Mail"], fontsize=8)
    ax.set_title(title, fontsize=10)
    ax.set_ylim(0, max(vals) * 1.22)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    ax.tick_params(labelsize=8)
fig.suptitle("Unadjusted outcome rates by arm (descriptive)", fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "04_rates_by_arm.png", dpi=170)
plt.close(fig)
log(f"  results/figures/04_rates_by_arm.png")

(LOGS / "04_business.log").write_text("\n".join(_lines) + "\n")
log("\nwrote results/04_business.csv and 2 figures")
