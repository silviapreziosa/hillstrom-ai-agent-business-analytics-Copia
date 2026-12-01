"""Stage 02: descriptive statistics and baseline balance."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy import stats

from common import (
    StageLogger,
    dump_json,
    get_run_id,
    load_config,
    read_raw_pandas,
    utc_now,
    write_csv,
)


def smd_continuous(m1, m0, s1, s0):
    denom = np.sqrt((s1**2 + s0**2) / 2.0)
    if denom == 0:
        return np.nan
    return (m1 - m0) / denom


def smd_binary(p1, p0):
    denom = np.sqrt((p1 * (1 - p1) + p0 * (1 - p0)) / 2.0)
    if denom == 0:
        return np.nan
    return (p1 - p0) / denom


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    arm_col = cfg["arms"]["column"]
    control = cfg["arms"]["control"]
    treatments = cfg["arms"]["treatments"]
    with StageLogger("02_descriptives", run_id) as log:
        log.log(f"=== Stage 02 descriptives | run {run_id} | {utc_now()} ===")
        df = read_raw_pandas()

        # Outcome descriptives by arm
        rows = []
        for arm in [control] + treatments:
            g = df[df[arm_col] == arm]
            n = len(g)
            rows.append(
                {
                    "arm": arm,
                    "n": n,
                    "visit_count": int(g["visit"].sum()),
                    "visit_rate": float(g["visit"].mean()),
                    "conversion_count": int(g["conversion"].sum()),
                    "conversion_rate": float(g["conversion"].mean()),
                    "spend_sum": float(g["spend"].sum()),
                    "spend_mean": float(g["spend"].mean()),
                    "spend_sd": float(g["spend"].std(ddof=1)),
                    "spend_median": float(g["spend"].median()),
                    "spend_max": float(g["spend"].max()),
                    "spend_zero_share": float((g["spend"] == 0).mean()),
                    "spend_mean_among_converters": float(
                        g.loc[g["conversion"] == 1, "spend"].mean()
                    ),
                }
            )
        outcome_desc = pd.DataFrame(rows)
        write_csv(outcome_desc, "descriptives_outcomes.csv")
        log.log(outcome_desc.to_string(index=False))

        # Balance table
        bal_rows = []

        def add_row(cov, level, typ, series, overall_mean, test_name, global_p):
            row = {
                "covariate": cov,
                "level": level,
                "type": typ,
                "overall": overall_mean,
                "control": float(series[control]),
                "global_test": test_name,
                "global_p": float(global_p) if global_p is not None else np.nan,
            }
            for t in treatments:
                row[arm_slug_key(t)] = float(series[t])
            for t in treatments:
                if typ == "continuous":
                    st = df.loc[df[arm_col] == t, cov]
                    sc = df.loc[df[arm_col] == control, cov]
                    row[f"smd_{arm_slug_key(t)}"] = smd_continuous(
                        st.mean(), sc.mean(), st.std(ddof=1), sc.std(ddof=1)
                    )
                else:
                    row[f"smd_{arm_slug_key(t)}"] = smd_binary(
                        series[t], series[control]
                    )
            bal_rows.append(row)

        def arm_slug_key(arm):
            return {"Mens E-Mail": "mens", "Womens E-Mail": "womens", "No E-Mail": "no_email"}[arm]

        # Continuous covariates
        for cov in [c for c in cfg["covariates"] if pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique() > 2]:
            series = df.groupby(arm_col)[cov].mean()
            groups = [df.loc[df[arm_col] == a, cov] for a in [control] + treatments]
            f_stat, p = stats.f_oneway(*groups)
            add_row(cov, "", "continuous", series, df[cov].mean(), "one_way_anova", p)

        # Binary covariates
        for cov in [c for c in cfg["covariates"] if set(df[c].unique()).issubset({0, 1})]:
            series = df.groupby(arm_col)[cov].mean()
            tab = pd.crosstab(df[arm_col], df[cov])
            chi2, p, dof, expected = stats.chi2_contingency(tab)
            add_row(cov, "1", "binary", series, df[cov].mean(), "chi_square", p)

        # Categorical covariates: one indicator per level
        for cov in [c for c in cfg["covariates"] if df[c].dtype == object and c != arm_col]:
            levels = sorted(df[cov].unique())
            tab = pd.crosstab(df[arm_col], df[cov])
            chi2, p, dof, expected = stats.chi2_contingency(tab)
            for level in levels:
                series = df.assign(_ind=(df[cov] == level).astype(int)).groupby(arm_col)["_ind"].mean()
                add_row(cov, str(level), "categorical_level", series, float((df[cov] == level).mean()), "chi_square", p)

        balance = pd.DataFrame(bal_rows)
        write_csv(balance, "table1_balance.csv")
        smd_cols = [c for c in balance.columns if c.startswith("smd_")]
        max_smd = float(balance[smd_cols].abs().max().max())
        log.log(balance.to_string(index=False))
        log.log(f"max absolute SMD across covariates/arms: {max_smd:.4f}")

        summary = {
            "n_rows": int(len(df)),
            "arm_counts": df[arm_col].value_counts().to_dict(),
            "max_abs_smd": max_smd,
            "n_covariate_rows": int(len(balance)),
            "note": "Balance is descriptive; it does not prove random assignment.",
            "timestamp_utc": utc_now(),
        }
        dump_json(summary, "descriptives_summary.json")
        log.log("PASS: descriptives written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
