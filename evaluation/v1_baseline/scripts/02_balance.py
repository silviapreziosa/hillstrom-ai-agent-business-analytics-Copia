"""02 — Baseline balance diagnostics and randomization-integrity permutation test.

Each contrast uses only the control arm and the relevant treatment arm
(M vs N and W vs N). The global test uses all three arms.

Outputs
-------
results/02_balance.csv
figures/balance_smd.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

CONTINUOUS = ["recency", "history"]
BINARY = ["newbie", "mens", "womens"]
CATEGORICAL = ["zip_code", "channel", "history_segment"]


def smd(x: np.ndarray, treat: np.ndarray) -> float:
    """Standardized mean difference vs control, pooled SD denominator."""
    x1, x0 = x[treat == 1], x[treat == 0]
    pooled = np.sqrt((x1.var(ddof=1) + x0.var(ddof=1)) / 2)
    if pooled == 0:
        return 0.0
    return float((x1.mean() - x0.mean()) / pooled)


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    print(f"[02] rows={len(df)}")
    arm_all = df["arm"].to_numpy()

    rows = []
    for code, arm_name in [("M", "Mens E-Mail"), ("W", "Womens E-Mail")]:
        sub = U.arm_subset(df, code)
        treat = (sub["arm"] == code).to_numpy(int)
        print(f"[02] contrast {code} vs N: n_treat={treat.sum()}, n_control={(1 - treat).sum()}")

        for var in CONTINUOUS:
            x = sub[var].to_numpy(float)
            d = U.welch_diff(x, treat)
            rows.append(
                {
                    "contrast": f"{code} vs N",
                    "covariate": var,
                    "level": "continuous",
                    "type": "continuous",
                    "mean_control": d["mean_control"],
                    "mean_treat": d["mean_treat"],
                    "smd": smd(x, treat),
                    "p_value": d["p_welch"],
                    "test": "Welch t-test",
                }
            )

        for var in BINARY:
            x = sub[var].to_numpy(float)
            tab = pd.crosstab(sub[var], sub["arm"])
            _, p, _, _ = stats.chi2_contingency(tab)
            rows.append(
                {
                    "contrast": f"{code} vs N",
                    "covariate": var,
                    "level": "binary",
                    "type": "binary",
                    "mean_control": x[treat == 0].mean(),
                    "mean_treat": x[treat == 1].mean(),
                    "smd": smd(x, treat),
                    "p_value": float(p),
                    "test": "chi-square (2x2)",
                }
            )

        for var in CATEGORICAL:
            tab = pd.crosstab(sub[var], sub["arm"])
            _, p, _, _ = stats.chi2_contingency(tab)
            for level in tab.index:
                d = (sub[var] == level).to_numpy(float)
                rows.append(
                    {
                        "contrast": f"{code} vs N",
                        "covariate": var,
                        "level": str(level),
                        "type": "categorical dummy",
                        "mean_control": d[treat == 0].mean(),
                        "mean_treat": d[treat == 1].mean(),
                        "smd": smd(d, treat),
                        "p_value": float(p),
                        "test": "chi-square (full table; p repeated per level)",
                    }
                )

    bal = pd.DataFrame(rows)

    # Three-arm joint tests (all arms at once)
    joint_rows = []
    for var in CONTINUOUS:
        groups = [df.loc[df["arm"] == a, var].to_numpy(float) for a in ["N", "M", "W"]]
        joint_rows.append(
            {
                "contrast": "3-arm joint",
                "covariate": var,
                "level": "continuous",
                "type": "continuous",
                "mean_control": np.nan,
                "mean_treat": np.nan,
                "smd": np.nan,
                "p_value": float(stats.f_oneway(*groups).pvalue),
                "test": "one-way ANOVA (3 arms)",
            }
        )
    for var in BINARY + CATEGORICAL:
        tab = pd.crosstab(df[var], df["arm"])
        _, p, _, _ = stats.chi2_contingency(tab)
        joint_rows.append(
            {
                "contrast": "3-arm joint",
                "covariate": var,
                "level": "all",
                "type": "categorical/binary",
                "mean_control": np.nan,
                "mean_treat": np.nan,
                "smd": np.nan,
                "p_value": float(p),
                "test": "chi-square (3 arms)",
            }
        )

    # Permutation test on maximum |SMD| across all covariates and both contrasts
    Z_cols, names = [], []
    for var in CONTINUOUS:
        x = df[var].to_numpy(float)
        Z_cols.append((x - x.mean()) / x.std(ddof=1))
        names.append(var)
    for var in BINARY:
        x = df[var].to_numpy(float)
        Z_cols.append((x - x.mean()) / x.std(ddof=1))
        names.append(var)
    for var in CATEGORICAL:
        for level in sorted(df[var].unique()):
            x = (df[var] == level).to_numpy(float)
            Z_cols.append((x - x.mean()) / x.std(ddof=1))
            names.append(f"{var}={level}")
    Z = np.column_stack(Z_cols).astype(np.float64)
    p_cols = Z.shape[1]
    print(f"[02] permutation max|SMD| over {p_cols} columns, {U.N_PERM} permutations")

    def max_abs_smd(labels: np.ndarray) -> float:
        means = np.empty((3, p_cols))
        for g, code in enumerate(["N", "M", "W"]):
            means[g] = Z[labels == code].mean(axis=0)
        return float(np.abs(means[1:, :] - means[0, :]).max())

    observed = max_abs_smd(arm_all)
    rng = np.random.default_rng(U.SEED)
    exceed = 0
    for _ in range(U.N_PERM):
        exceed += max_abs_smd(rng.permutation(arm_all)) >= observed
    p_perm = (1 + exceed) / (U.N_PERM + 1)
    print(f"[02] observed max|SMD|={observed:.4f}; permutation p={p_perm:.4f}")

    global_row = pd.DataFrame(
        [
            {
                "contrast": "GLOBAL",
                "covariate": "max |SMD| (all covariates, both contrasts)",
                "level": "",
                "type": "global",
                "mean_control": np.nan,
                "mean_treat": np.nan,
                "smd": observed,
                "p_value": p_perm,
                "test": f"label permutation, {U.N_PERM} perms, seed {U.SEED}",
            }
        ]
    )
    bal = pd.concat([bal, pd.DataFrame(joint_rows), global_row], ignore_index=True)
    bal.to_csv(U.RESULTS_DIR / "02_balance.csv", index=False)
    print(f"[02] wrote results/02_balance.csv rows={len(bal)}")

    # Figure
    plot = bal[(bal["type"] != "global") & (bal["contrast"] != "3-arm joint")].copy()
    plot["abs_smd"] = plot["smd"].abs()
    plot = plot.sort_values("abs_smd", ascending=True)
    fig, ax = plt.subplots(figsize=(7, max(4, 0.25 * len(plot))))
    y = np.arange(len(plot))
    colors = {"M vs N": "tab:blue", "W vs N": "tab:orange"}
    for c, grp in plot.groupby("contrast"):
        ax.scatter(grp["smd"], y[plot["contrast"] == c], label=c, s=22, color=colors[c])
    ax.axvline(0, color="black", lw=0.8)
    for thr in (-0.1, 0.1):
        ax.axvline(thr, color="red", ls="--", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.covariate}: {r.level}" for r in plot.itertuples()], fontsize=7)
    ax.set_xlabel("Standardized mean difference vs No E-Mail")
    ax.set_title("Baseline balance (dashed = |SMD| 0.10)")
    ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(U.FIG_DIR / "balance_smd.png", dpi=150)
    plt.close(fig)
    print("[02] wrote figures/balance_smd.png")

    flagged = bal[(bal["smd"].abs() >= 0.10)]
    print(f"[02] rows with |SMD| >= 0.10: {len(flagged)}")
    print("[02] DONE")


if __name__ == "__main__":
    main()
