"""04 — Covariate-adjusted ITT estimates (secondary precision check).

Adjusted models add pre-specified baseline covariates to the primary specifications.
They are robustness/precision checks, not a different identification strategy: the
design identifies ITT; adjustment can only improve precision or reveal imbalance.

Outputs
-------
results/04_itt_adjusted.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

FORMULA_RHS = (
    "C(arm, Treatment('N')) + C(recency) + C(history_segment) + "
    "mens + womens + C(zip_code) + newbie + C(channel)"
)


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    print(f"[04] rows={len(df)}; formula: y ~ {FORMULA_RHS}")

    rows = []
    fits = {}
    for outcome in U.OUTCOMES:
        fit = smf.ols(f"{outcome} ~ {FORMULA_RHS}", data=df).fit(cov_type="HC3")
        fits[outcome] = fit
        for term, code, arm_name in [
            ("C(arm, Treatment('N'))[T.M]", "M", "Mens E-Mail"),
            ("C(arm, Treatment('N'))[T.W]", "W", "Womens E-Mail"),
        ]:
            est = float(fit.params[term])
            se = float(fit.bse[term])
            scale = 100.0 if outcome in ("visit", "conversion") else 1.0
            rows.append(
                {
                    "contrast": f"{code} vs N",
                    "treatment_arm": arm_name,
                    "outcome": outcome,
                    "unit": "pp" if outcome in ("visit", "conversion") else "USD",
                    "n": int(fit.nobs),
                    "estimate": est * scale,
                    "se_hc3": se * scale,
                    "ci_lo_95": (est - U.Z_975 * se) * scale,
                    "ci_hi_95": (est + U.Z_975 * se) * scale,
                    "z": est / se,
                    "p_raw": float(2 * stats.norm.sf(abs(est / se))),
                    "p_statsmodels_t": float(fit.pvalues[term]),
                    "r_squared": float(fit.rsquared),
                    "df_resid": float(fit.df_resid),
                }
            )
        print(f"[04] {outcome}: n={int(fit.nobs)}, R2={fit.rsquared:.4f}")

    adj = pd.DataFrame(rows)
    adj["p_holm"] = U.holm(adj["p_raw"].to_numpy())
    adj.to_csv(U.RESULTS_DIR / "04_itt_adjusted.csv", index=False)
    print(f"[04] wrote results/04_itt_adjusted.csv rows={len(adj)}")

    show = adj[["contrast", "outcome", "estimate", "se_hc3", "ci_lo_95", "ci_hi_95", "p_raw", "p_holm"]].copy()
    for c in ["estimate", "se_hc3", "ci_lo_95", "ci_hi_95"]:
        show[c] = show[c].round(4)
    show["p_raw"] = show["p_raw"].map(lambda v: f"{v:.4g}")
    show["p_holm"] = show["p_holm"].map(lambda v: f"{v:.4g}")
    print("[04] adjusted ITT estimates:\n", show.to_string(index=False))
    print("[04] DONE")


if __name__ == "__main__":
    main()
