"""05 — Sensitivity analyses for the primary ITT contrasts.

Checks
------
1. De-duplicated sample (exact duplicate rows removed) — duplicates retained in primary.
2. Spend winsorization: literal pre-specified pooled 99th percentile, plus a documented
   diagnostic variant because the pooled 99th percentile is degenerate (see log).
3. log1p(spend) estimated on the log scale (never back-transformed as a mean effect).
4. Logistic regression average marginal effects (g-computation) for visit/conversion.
5. Stratified BCa and percentile bootstrap CIs for the spend contrasts.
6. statsmodels HC3 two-arm regression as an implementation cross-check.

Outputs
-------
results/05_sensitivity.csv
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

warnings.filterwarnings("ignore", category=FutureWarning)


def bca_spend(y: np.ndarray, treat: np.ndarray, n_boot: int, rng: np.random.Generator) -> dict:
    """Stratified bootstrap of a two-group mean difference with BCa interval."""
    y1, y0 = y[treat == 1], y[treat == 0]
    n1, n0 = len(y1), len(y0)
    theta = y1.mean() - y0.mean()
    boot = np.empty(n_boot)
    for b in range(n_boot):
        b1 = y1[rng.integers(0, n1, n1)]
        b0 = y0[rng.integers(0, n0, n0)]
        boot[b] = b1.mean() - b0.mean()
    se_boot = float(boot.std(ddof=1))
    ci_pct = (float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5)))

    # Jackknife acceleration for the two-sample difference
    s1, s0 = y1.sum(), y0.sum()
    loo1 = (s1 - y1) / (n1 - 1) - y0.mean()
    loo0 = y1.mean() - (s0 - y0) / (n0 - 1)
    loo = np.concatenate([loo1, loo0])
    d = loo.mean() - loo
    denom = 6.0 * (np.sum(d ** 2) ** 1.5)
    a = float(np.sum(d ** 3) / denom) if denom != 0 else 0.0
    z0 = stats.norm.ppf(np.clip((boot < theta).mean(), 1 / (n_boot + 1), 1 - 1 / (n_boot + 1)))
    alphas = []
    for q in (0.025, 0.975):
        zq = stats.norm.ppf(q)
        alphas.append(stats.norm.cdf(z0 + (z0 + zq) / (1 - a * (z0 + zq))))
    ci_bca = (float(np.percentile(boot, 100 * alphas[0])), float(np.percentile(boot, 100 * alphas[1])))
    return {"se_boot": se_boot, "ci_pct_lo": ci_pct[0], "ci_pct_hi": ci_pct[1],
            "ci_bca_lo": ci_bca[0], "ci_bca_hi": ci_bca[1], "accel": a, "z0": float(z0)}


def logit_ame(df: pd.DataFrame, outcome: str, code: str) -> dict:
    """Average marginal effect of one treatment arm from a logistic model (delta method)."""
    sub = U.arm_subset(df, code)
    y = sub[outcome].to_numpy(float)
    d = (sub["arm"] == code).to_numpy(float)
    X = np.column_stack([np.ones(len(sub)), d])
    model = sm.GLM(y, X, family=sm.families.Binomial())
    fit = model.fit(cov_type="HC3")
    beta = fit.params
    V = fit.cov_params()

    def ame(b):
        p1 = expit(b[0] + b[1])
        p0 = expit(b[0])
        return p1 - p0  # both potential outcomes evaluated for the same X (constant here)

    est = float(ame(beta))
    grad = np.zeros(len(beta))
    for j in range(len(beta)):
        h = 1e-6 * max(1.0, abs(beta[j]))
        bp = beta.copy()
        bm = beta.copy()
        bp[j] += h
        bm[j] -= h
        grad[j] = (ame(bp) - ame(bm)) / (2 * h)
    se = float(np.sqrt(grad @ V @ grad))
    p = float(2 * stats.norm.sf(abs(est / se)))
    return {
        "estimate": est,
        "se": se,
        "ci_lo": est - U.Z_975 * se,
        "ci_hi": est + U.Z_975 * se,
        "p": p,
        "n_treat": int(d.sum()),
        "n_control": int((1 - d).sum()),
    }


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    primary = pd.read_csv(U.RESULTS_DIR / "03_itt_main.csv")
    rows = []

    def add(contrast, outcome, method, est, se, lo, hi, p, note, scale=1.0, n=None):
        rows.append(
            {
                "contrast": contrast,
                "outcome": outcome,
                "method": method,
                "estimate": est * scale,
                "se": se * scale if se is not None else np.nan,
                "ci_lo": lo * scale if lo is not None else np.nan,
                "ci_hi": hi * scale if hi is not None else np.nan,
                "p": p,
                "n": n if n is not None else len(df),
                "note": note,
            }
        )

    # --- 1. De-duplicated sample -------------------------------------------------
    dedup = df.drop_duplicates()
    print(f"[05] de-duplication: {len(df)} -> {len(dedup)} rows (dropped {len(df) - len(dedup)} exact duplicates)")
    for code in ["M", "W"]:
        for outcome in U.OUTCOMES:
            d = U.group_diff(dedup, outcome, code)
            scale = 100.0 if outcome in ("visit", "conversion") else 1.0
            add(f"{code} vs N", outcome, "dedup", d["estimate"], d["se"], d["ci_lo"], d["ci_hi"],
                d["p_raw"], "exact duplicate rows removed (no customer id; sensitivity only)", scale,
                n=len(dedup))

    # --- 2. Spend winsorization --------------------------------------------------
    q99_all = float(np.percentile(df["spend"], 99))
    pos = df.loc[df["spend"] > 0, "spend"]
    q99_pos = float(np.percentile(pos, 99))
    print(f"[05] spend 99th percentile pooled={q99_all:.2f}; 99th percentile of positive spend={q99_pos:.2f}")
    tmp = df.copy()
    tmp["spend_w"] = np.minimum(tmp["spend"], q99_all)
    tmp["spend_wpos"] = np.where(tmp["spend"] > 0, np.minimum(tmp["spend"], q99_pos), 0.0)
    for code in ["M", "W"]:
        d = U.group_diff(tmp, "spend_w", code)
        add(f"{code} vs N", "spend", "winsor_p99_pooled",
            d["estimate"], d["se"], d["ci_lo"], d["ci_hi"], d["p_raw"],
            f"literal pre-specification; pooled q99={q99_all:.4f} is 0 given 99.02% zeros")
        d = U.group_diff(tmp, "spend_wpos", code)
        add(f"{code} vs N", "spend", "winsor_p99_positive_DIAGNOSTIC",
            d["estimate"], d["se"], d["ci_lo"], d["ci_hi"], d["p_raw"],
            f"NOT pre-specified; caps positive spend at q99(+)={q99_pos:.2f}; reported as diagnostic")

    # --- 3. log1p spend ----------------------------------------------------------
    tmp2 = df.copy()
    tmp2["log1p_spend"] = np.log1p(tmp2["spend"])
    for code in ["M", "W"]:
        d = U.group_diff(tmp2, "log1p_spend", code)
        add(f"{code} vs N", "spend", "log_scale",
            d["estimate"], d["se"], d["ci_lo"], d["ci_hi"], d["p_raw"],
            "log-scale difference; not a mean-dollar effect")

    # --- 4. Logistic AMEs --------------------------------------------------------
    for code in ["M", "W"]:
        for outcome in ["visit", "conversion"]:
            r = logit_ame(df, outcome, code)
            add(f"{code} vs N", outcome, "logistic_AME", r["estimate"], r["se"],
                r["ci_lo"], r["ci_hi"], r["p"], "average marginal effect, HC3 delta method", 100.0)

    # --- 5. Bootstrap CIs for spend ---------------------------------------------
    rng = np.random.default_rng(U.SEED)
    for code in ["M", "W"]:
        sub = U.arm_subset(df, code)
        r = bca_spend(sub["spend"].to_numpy(float), (sub["arm"] == code).to_numpy(int), U.N_BOOT, rng)
        add(f"{code} vs N", "spend", "bootstrap_BCa",
            float(U.group_diff(df, "spend", code)["estimate"]), r["se_boot"],
            r["ci_bca_lo"], r["ci_bca_hi"], np.nan,
            f"stratified bootstrap B={U.N_BOOT}, seed={U.SEED}; percentile CI "
            f"[{r['ci_pct_lo']:.3f}, {r['ci_pct_hi']:.3f}]; acceleration={r['accel']:.4f}")

    # --- 6. statsmodels HC3 cross-check -----------------------------------------
    for code in ["M", "W"]:
        sub = U.arm_subset(df, code).copy()
        sub["d"] = (sub["arm"] == code).astype(int)
        for outcome in U.OUTCOMES:
            fit = smf.ols(f"{outcome} ~ d", data=sub).fit(cov_type="HC3")
            est, se = float(fit.params["d"]), float(fit.bse["d"])
            scale = 100.0 if outcome in ("visit", "conversion") else 1.0
            add(f"{code} vs N", outcome, "statsmodels_HC3",
                est, se, est - U.Z_975 * se, est + U.Z_975 * se,
                float(2 * stats.norm.sf(abs(est / se))),
                "implementation cross-check against manual Welch formula", scale)

    sens = pd.DataFrame(rows)

    # Merge primary reference and mark consistency
    prim = primary.set_index(["contrast", "outcome"])[["estimate", "p_raw"]]
    sens["primary_estimate"] = [
        np.nan if r.method == "log_scale" else prim.loc[(r.contrast, r.outcome), "estimate"]
        for r in sens.itertuples()
    ]
    sens["delta_vs_primary"] = sens["estimate"] - sens["primary_estimate"]
    sign_ref = [prim.loc[(r.contrast, r.outcome), "estimate"] for r in sens.itertuples()]
    sens["same_sign_as_primary"] = np.sign(sens["estimate"]) == np.sign(sign_ref)
    sens["ci_excludes_zero"] = (sens["ci_lo"] > 0) | (sens["ci_hi"] < 0)
    primary_sig = prim["p_raw"] < 0.05
    sens["primary_sig"] = [bool(primary_sig.loc[(r.contrast, r.outcome)]) for r in sens.itertuples()]
    sens["consistent_with_primary"] = sens["same_sign_as_primary"] & (
        sens["ci_excludes_zero"] == sens["primary_sig"]
    )
    sens.to_csv(U.RESULTS_DIR / "05_sensitivity.csv", index=False)
    print(f"[05] wrote results/05_sensitivity.csv rows={len(sens)}")

    keep = ["contrast", "outcome", "method", "estimate", "ci_lo", "ci_hi", "consistent_with_primary"]
    out = sens[keep].copy()
    for c in ["estimate", "ci_lo", "ci_hi"]:
        out[c] = out[c].round(3)
    print(out.to_string(index=False))
    print("[05] DONE")


if __name__ == "__main__":
    main()
