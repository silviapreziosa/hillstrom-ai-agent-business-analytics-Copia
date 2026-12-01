"""Stage 05: pre-specified sensitivity and secondary analyses."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

from common import (
    StageLogger,
    dump_json,
    get_run_id,
    load_config,
    read_raw_pandas,
    utc_now,
    write_csv,
)
from estimators import binary_diff, holm_adjust, welch_diff


def effect_row(df, arm_col, treatment, control, outcome, meta, test_id, alpha):
    gt = df.loc[df[arm_col] == treatment, meta["column"]].to_numpy()
    gc = df.loc[df[arm_col] == control, meta["column"]].to_numpy()
    if meta["type"] == "binary":
        res = binary_diff(int(gt.sum()), len(gt), int(gc.sum()), len(gc), alpha)
        return {
            "test_id": test_id,
            "treatment": treatment,
            "control": control,
            "outcome": outcome,
            "outcome_type": "binary",
            "unit": meta["unit"],
            "n_treat": res["n_treat"],
            "n_control": res["n_control"],
            "mean_treat": res["p_treat"],
            "mean_control": res["p_control"],
            "diff_natural": res["diff_natural"],
            "diff": 100.0 * res["diff_natural"],
            "se": 100.0 * res["se_natural"],
            "ci_lo": 100.0 * res["ci_lo_natural"],
            "ci_hi": 100.0 * res["ci_hi_natural"],
            "p_raw": res["p_value"],
            "method": "two_proportion_z",
            "ci_method": "newcombe",
        }
    res = welch_diff(gt, gc, alpha)
    return {
        "test_id": test_id,
        "treatment": treatment,
        "control": control,
        "outcome": outcome,
        "outcome_type": "continuous",
        "unit": meta["unit"],
        "n_treat": res["n_treat"],
        "n_control": res["n_control"],
        "mean_treat": res["mean_treat"],
        "mean_control": res["mean_control"],
        "diff_natural": res["diff_natural"],
        "diff": res["diff_natural"],
        "se": res["se_natural"],
        "ci_lo": res["ci_lo_natural"],
        "ci_hi": res["ci_hi_natural"],
        "p_raw": res["p_value"],
        "method": "welch_t",
        "ci_method": "welch_t",
    }


def family_frame(df, cfg, alpha, prefix):
    rows = []
    for i, spec in enumerate(cfg["family"]["tests"], start=1):
        rows.append(
            effect_row(
                df,
                cfg["arms"]["column"],
                spec["treatment"],
                spec["control"],
                spec["outcome"],
                cfg["outcomes"][spec["outcome"]],
                f"{prefix}{i:02d}",
                alpha,
            )
        )
    out = pd.DataFrame(rows)
    out["p_holm"] = holm_adjust(out["p_raw"].to_numpy())
    return out


def permutation_tests(df, cfg):
    arm_col = cfg["arms"]["column"]
    outcomes = ["visit", "conversion", "spend"]
    specs = list(cfg["family"]["tests"]) + [
        {
            "treatment": cfg["head_to_head"]["treatment"],
            "control": cfg["head_to_head"]["control"],
            "outcome": o,
        }
        for o in outcomes
    ]
    n_perm = int(cfg["permutations"])
    base_seed = int(cfg["seed"])
    rows = []
    for j, spec in enumerate(specs):
        t, c, o = spec["treatment"], spec["control"], spec["outcome"]
        sub = df[df[arm_col].isin([t, c])]
        y1 = sub.loc[sub[arm_col] == t, o].to_numpy(dtype=float)
        y0 = sub.loc[sub[arm_col] == c, o].to_numpy(dtype=float)
        n1, n0 = len(y1), len(y0)
        y = np.concatenate([y1, y0])
        obs = y1.mean() - y0.mean()
        rng = np.random.default_rng(base_seed + j)
        null = np.empty(n_perm, dtype=float)
        for k in range(n_perm):
            perm = rng.permutation(n1 + n0)
            null[k] = y[perm[:n1]].sum() / n1 - y[perm[n1:]].sum() / n0
        p_perm = (np.sum(np.abs(null) >= abs(obs)) + 1) / (n_perm + 1)
        rows.append(
            {
                "treatment": t,
                "control": c,
                "outcome": o,
                "observed_diff_natural": float(obs),
                "p_permutation": float(p_perm),
                "n_permutations": n_perm,
                "seed": base_seed + j,
                "method": "label permutation preserving arm sizes",
                "unit": cfg["outcomes"][o]["unit"],
            }
        )
    return pd.DataFrame(rows)


def adjusted_models(df, cfg):
    arm_col = cfg["arms"]["column"]
    control = cfg["arms"]["control"]
    treatments = cfg["arms"]["treatments"]
    d = df.copy()
    d["treat_mens"] = (d[arm_col] == treatments[0]).astype(float)
    d["treat_womens"] = (d[arm_col] == treatments[1]).astype(float)
    d = d[d[arm_col].isin([control] + treatments)].copy()

    cat_cols = [c for c in cfg["covariates"] if d[c].dtype == object]
    num_cols = [c for c in cfg["covariates"] if c not in cat_cols]
    dummies = pd.get_dummies(d[cat_cols], drop_first=True, dtype=float)
    X = pd.concat([d[num_cols].astype(float), dummies, d[["treat_mens", "treat_womens"]]], axis=1)
    X = sm.add_constant(X, has_constant="add")

    rows = []
    for outcome, meta in cfg["outcomes"].items():
        y = d[meta["column"]].astype(float)
        model = sm.OLS(y, X).fit(cov_type="HC3")
        params = model.params
        cov = model.cov_params()
        for label, col in (("Mens E-Mail", "treat_mens"), ("Womens E-Mail", "treat_womens")):
            est = float(params[col])
            se = float(np.sqrt(cov.loc[col, col]))
            ci = model.conf_int().loc[col]
            rows.append(
                {
                    "outcome": outcome,
                    "contrast": f"{label} vs {control}",
                    "outcome_type": meta["type"],
                    "unit": meta["unit"],
                    "estimate_natural": est,
                    "estimate": 100.0 * est if meta["type"] == "binary" else est,
                    "se": 100.0 * se if meta["type"] == "binary" else se,
                    "ci_lo": 100.0 * ci[0] if meta["type"] == "binary" else ci[0],
                    "ci_hi": 100.0 * ci[1] if meta["type"] == "binary" else ci[1],
                    "p_value": float(model.pvalues[col]),
                    "method": "OLS with HC3, pre-specified covariates",
                    "n": int(model.nobs),
                }
            )
        # Direct head-to-head adjusted contrast.
        b = params["treat_mens"] - params["treat_womens"]
        v = (
            cov.loc["treat_mens", "treat_mens"]
            + cov.loc["treat_womens", "treat_womens"]
            - 2 * cov.loc["treat_mens", "treat_womens"]
        )
        se_b = float(np.sqrt(v))
        z = b / se_b
        from scipy import stats

        p_b = float(2 * stats.norm.sf(abs(z)))
        ci_b = (b - 1.96 * se_b, b + 1.96 * se_b)
        rows.append(
            {
                "outcome": outcome,
                "contrast": "Mens E-Mail vs Womens E-Mail",
                "outcome_type": meta["type"],
                "unit": meta["unit"],
                "estimate_natural": float(b),
                "estimate": 100.0 * b if meta["type"] == "binary" else float(b),
                "se": 100.0 * se_b if meta["type"] == "binary" else se_b,
                "ci_lo": 100.0 * ci_b[0] if meta["type"] == "binary" else ci_b[0],
                "ci_hi": 100.0 * ci_b[1] if meta["type"] == "binary" else ci_b[1],
                "p_value": p_b,
                "method": "OLS with HC3, pre-specified covariates; direct linear contrast",
                "n": int(model.nobs),
            }
        )
    return pd.DataFrame(rows)


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    alpha = cfg["family"]["alpha"]
    with StageLogger("05_sensitivity", run_id) as log:
        log.log(f"=== Stage 05 sensitivity | run {run_id} | {utc_now()} ===")
        df = read_raw_pandas()

        # Head-to-head secondary contrast.
        h2h_rows = []
        for i, outcome in enumerate(cfg["outcomes"], start=1):
            h2h_rows.append(
                effect_row(
                    df,
                    cfg["arms"]["column"],
                    cfg["head_to_head"]["treatment"],
                    cfg["head_to_head"]["control"],
                    outcome,
                    cfg["outcomes"][outcome],
                    f"H{i:02d}",
                    alpha,
                )
            )
        h2h = pd.DataFrame(h2h_rows)
        write_csv(h2h, "sensitivity_head_to_head.csv")

        # Exact-duplicate exclusion sensitivity.
        dedup = df.drop_duplicates(keep="first").copy()
        dedup_est = family_frame(dedup, cfg, alpha, "D")
        dedup_est["rows_before"] = len(df)
        dedup_est["rows_after"] = len(dedup)
        dedup_est["rows_dropped"] = len(df) - len(dedup)
        write_csv(dedup_est, "sensitivity_dedup.csv")

        # Spend tail sensitivities.
        tail_rows = []
        q99 = float(df["spend"].quantile(0.99))
        wins = df.copy()
        wins["spend"] = wins["spend"].clip(upper=q99)
        drop499 = df[df["spend"] != 499.0].copy()
        tail_contrasts = [
            (cfg["arms"]["treatments"][0], cfg["arms"]["control"]),
            (cfg["arms"]["treatments"][1], cfg["arms"]["control"]),
            (cfg["head_to_head"]["treatment"], cfg["head_to_head"]["control"]),
        ]
        degenerate_winsor = q99 <= 0
        for label, frame in (("winsorize_spend_p99", wins), ("drop_spend_499", drop499)):
            for treatment, control in tail_contrasts:
                if label == "winsorize_spend_p99" and degenerate_winsor:
                    tail_rows.append(
                        {
                            "test_id": f"{label}_{treatment.replace(' ', '_')}_vs_{control.replace(' ', '_')}",
                            "treatment": treatment,
                            "control": control,
                            "outcome": "spend",
                            "outcome_type": "continuous",
                            "unit": "USD per randomized row",
                            "n_treat": int((frame[cfg["arms"]["column"]] == treatment).sum()),
                            "n_control": int((frame[cfg["arms"]["column"]] == control).sum()),
                            "mean_treat": 0.0,
                            "mean_control": 0.0,
                            "diff_natural": 0.0,
                            "diff": 0.0,
                            "se": np.nan,
                            "ci_lo": np.nan,
                            "ci_hi": np.nan,
                            "p_raw": np.nan,
                            "method": "not estimable",
                            "ci_method": "not estimable",
                            "sensitivity": label,
                            "threshold_p99": q99,
                            "rows_used": len(frame),
                            "note": "Degenerate: pooled p99 of spend is 0, so all values are clipped to zero.",
                        }
                    )
                    continue
                r = effect_row(
                    frame,
                    cfg["arms"]["column"],
                    treatment,
                    control,
                    "spend",
                    cfg["outcomes"]["spend"],
                    f"{label}_{treatment.replace(' ', '_')}_vs_{control.replace(' ', '_')}",
                    alpha,
                )
                r["sensitivity"] = label
                r["threshold_p99"] = q99
                r["rows_used"] = len(frame)
                r["note"] = ""
                tail_rows.append(r)
        tail = pd.DataFrame(tail_rows)
        write_csv(tail, "sensitivity_spend_tail.csv")

        # Covariate-adjusted secondary models.
        adjusted = adjusted_models(df, cfg)
        write_csv(adjusted, "sensitivity_adjusted.csv")

        # Randomization inference.
        perm = permutation_tests(df, cfg)
        write_csv(perm, "sensitivity_permutation.csv")

        # Optional analyses not run.
        optional = pd.DataFrame(
            [
                {
                    "analysis": "bca_bootstrap",
                    "status": "not run",
                    "reason": "Disabled by config; required checks prioritized.",
                },
                {
                    "analysis": "extensive_subgroups",
                    "status": "not run",
                    "reason": "Disabled by config; not part of confirmatory family.",
                },
            ]
        )
        write_csv(optional, "optional_analyses.csv")

        log.log("Head-to-head:")
        log.log(h2h.to_string(index=False))
        log.log(f"Dedup: {len(df)} -> {len(dedup)} rows")
        log.log(dedup_est.to_string(index=False))
        log.log("Spend tail:")
        log.log(tail.to_string(index=False))
        log.log("Adjusted:")
        log.log(adjusted.to_string(index=False))
        log.log("Permutation:")
        log.log(perm.to_string(index=False))

        summary = {
            "dedup_rows_before": int(len(df)),
            "dedup_rows_after": int(len(dedup)),
            "spend_p99": q99,
            "winsorize_spend_p99_degenerate": bool(q99 <= 0),
            "n_permutations": int(cfg["permutations"]),
            "seed": int(cfg["seed"]),
            "optional_not_run": ["bca_bootstrap", "extensive_subgroups"],
            "timestamp_utc": utc_now(),
        }
        dump_json(summary, "sensitivity_summary.json")
        log.log("PASS: sensitivity analyses written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
