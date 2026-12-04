"""Figure: the six confirmatory ITT contrasts with 95% CIs.

Added 2026-12-04 during the pre-submission review. Reads only
results/analysis/primary_results.csv (written by src/05); computes nothing new.
Output: results/analysis/figure_primary_effects.png
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "analysis" / "primary_results.csv"
OUT = ROOT / "results" / "analysis" / "figure_primary_effects.png"

with open(SRC, newline="") as f:
    rows = list(csv.DictReader(f))

panels = [("visit", "Visit (pp)", 100),
          ("conversion", "Conversion (pp)", 100),
          ("spend", "Spend (USD per customer)", 1)]
colors = {"Mens": "#2a6f97", "Womens": "#c05640"}

fig, axes = plt.subplots(1, 3, figsize=(11, 2.8))
for ax, (outcome, title, scale) in zip(axes, panels):
    sub = [r for r in rows if r["outcome"] == outcome]
    for i, r in enumerate(sub):
        arm = r["pair"].split()[0]
        est = float(r["estimate"]) * scale
        lo, hi = float(r["ci_lo"]) * scale, float(r["ci_hi"]) * scale
        ax.errorbar(est, i, xerr=[[est - lo], [hi - est]], fmt="o",
                    color=colors[arm], capsize=4)
    ax.axvline(0, color="grey", lw=0.8, ls="--")
    ax.set_yticks(range(len(sub)))
    ax.set_yticklabels([r["pair"].split()[0] + " vs No E-Mail" for r in sub])
    ax.set_ylim(-0.6, len(sub) - 0.4)
    ax.set_title(title, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("ITT effects of assignment, 95% CIs (all six Holm p < 0.05)", fontsize=11)
fig.tight_layout()
fig.savefig(OUT, dpi=150)
print(f"wrote {OUT.relative_to(ROOT)}")
