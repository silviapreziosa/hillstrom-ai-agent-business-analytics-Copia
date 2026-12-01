"""Stage 06: build the key -> value -> source traceability map."""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from common import (
    RESULTS_DIR,
    StageLogger,
    arm_slug,
    dump_json,
    get_run_id,
    load_config,
    read_csv,
    utc_now,
    write_csv,
)


def fmt_int(v):
    return f"{int(v):,}"


def fmt_pct(v):
    return f"{100.0 * float(v):.2f}%"


def fmt_pp(v):
    return f"{float(v):.3f} pp"


def fmt_usd(v):
    return f"{float(v):.3f} USD"


def fmt_p(v):
    v = float(v)
    if v < 0.0001:
        return "<0.0001"
    return f"{v:.4f}"


def fmt_num(v):
    return f"{float(v):.4f}"


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    with StageLogger("06_traceability", run_id) as log:
        log.log(f"=== Stage 06 traceability | run {run_id} | {utc_now()} ===")
        entries = {}

        def add(key, value, unit, source, script, display):
            if key in entries:
                raise ValueError(f"Duplicate traceability key: {key}")
            entries[key] = {
                "key": key,
                "value": "" if value is None else str(value),
                "display": display,
                "unit": unit,
                "source_file": source,
                "generating_script": script,
                "report_location": "",
            }

        with open(RESULTS_DIR / "audit_summary.json", encoding="utf-8") as fh:
            audit = json.load(fh)
        add("audit.n_rows", audit["n_rows"], "rows", "results/audit_summary.json", "scripts/01_audit.py", fmt_int(audit["n_rows"]))
        add("audit.n_columns", audit["n_columns"], "columns", "results/audit_summary.json", "scripts/01_audit.py", fmt_int(audit["n_columns"]))
        add("audit.n_missing_cells", audit["n_missing_cells"], "cells", "results/audit_summary.json", "scripts/01_audit.py", fmt_int(audit["n_missing_cells"]))
        add("audit.n_invariants", audit["n_invariants"], "checks", "results/audit_summary.json", "scripts/01_audit.py", fmt_int(audit["n_invariants"]))
        add("audit.n_invariants_failed", audit["n_invariants_failed"], "checks", "results/audit_summary.json", "scripts/01_audit.py", fmt_int(audit["n_invariants_failed"]))
        add("audit.n_duplicate_excess", audit["duplicate_excess_rows"], "rows", "results/audit_duplicates.csv", "scripts/01_audit.py", fmt_int(audit["duplicate_excess_rows"]))
        add("audit.n_duplicate_groups", audit["duplicate_groups"], "groups", "results/audit_duplicates.csv", "scripts/01_audit.py", fmt_int(audit["duplicate_groups"]))
        add(
            "audit.duplicate_share_pct",
            audit["duplicate_excess_rows"] / audit["n_rows"],
            "share",
            "results/audit_duplicates.csv",
            "scripts/01_audit.py",
            fmt_pct(audit["duplicate_excess_rows"] / audit["n_rows"]),
        )

        dup_arm = read_csv("audit_duplicates_by_arm.csv")
        for _, r in dup_arm.iterrows():
            s = arm_slug(r["segment"])
            add(f"dup.{s}.excess", int(r["excess_duplicate_rows"]), "rows", "results/audit_duplicates_by_arm.csv", "scripts/01_audit.py", fmt_int(r["excess_duplicate_rows"]))
            add(f"dup.{s}.share", float(r["excess_share"]), "share", "results/audit_duplicates_by_arm.csv", "scripts/01_audit.py", fmt_pct(r["excess_share"]))

        desc = read_csv("descriptives_outcomes.csv")
        for _, r in desc.iterrows():
            s = arm_slug(r["arm"])
            for col, unit, fmt in (
                ("n", "rows", fmt_int),
                ("visit_count", "rows", fmt_int),
                ("visit_rate", "share", fmt_pct),
                ("conversion_count", "rows", fmt_int),
                ("conversion_rate", "share", fmt_pct),
                ("spend_sum", "USD", fmt_usd),
                ("spend_mean", "USD per randomized row", fmt_usd),
                ("spend_mean_among_converters", "USD among converters", fmt_usd),
                ("spend_median", "USD", fmt_usd),
                ("spend_max", "USD", fmt_usd),
            ):
                add(f"arm.{s}.{col}", r[col], unit, "results/descriptives_outcomes.csv", "scripts/02_descriptives.py", fmt(r[col]))

        with open(RESULTS_DIR / "descriptives_summary.json", encoding="utf-8") as fh:
            dsum = json.load(fh)
        add("balance.max_abs_smd", dsum["max_abs_smd"], "standardized mean difference", "results/table1_balance.csv", "scripts/02_descriptives.py", fmt_num(dsum["max_abs_smd"]))
        add("balance.n_rows", dsum["n_covariate_rows"], "rows", "results/table1_balance.csv", "scripts/02_descriptives.py", fmt_int(dsum["n_covariate_rows"]))
        bal = read_csv("table1_balance.csv")
        add("balance.global_p_min", bal["global_p"].min(), "p-value", "results/table1_balance.csv", "scripts/02_descriptives.py", fmt_p(bal["global_p"].min()))
        add("balance.global_p_max", bal["global_p"].max(), "p-value", "results/table1_balance.csv", "scripts/02_descriptives.py", fmt_p(bal["global_p"].max()))

        est = read_csv("estimates_primary.csv")
        for _, r in est.iterrows():
            s = f"{arm_slug(r['treatment'])}_{r['outcome']}"
            is_bin = r["outcome_type"] == "binary"
            unit = "pp" if is_bin else "USD per randomized row"
            fmt_effect = fmt_pp if is_bin else fmt_usd
            add(f"est.{s}.diff_value", r["diff"], unit, "results/estimates_primary.csv", "scripts/03_primary.py", fmt_effect(r["diff"]))
            add(f"est.{s}.diff", r["diff"], unit, "results/estimates_primary.csv", "scripts/03_primary.py", fmt_effect(r["diff"]))
            add(f"est.{s}.ci_lo", r["ci_lo"], unit, "results/estimates_primary.csv", "scripts/03_primary.py", fmt_effect(r["ci_lo"]))
            add(f"est.{s}.ci_hi", r["ci_hi"], unit, "results/estimates_primary.csv", "scripts/03_primary.py", fmt_effect(r["ci_hi"]))
            add(
                f"est.{s}.ci",
                f"[{r['ci_lo']}, {r['ci_hi']}]",
                unit,
                "results/estimates_primary.csv",
                "scripts/03_primary.py",
                f"[{fmt_effect(r['ci_lo'])}, {fmt_effect(r['ci_hi'])}]",
            )
            add(f"est.{s}.p_raw", r["p_raw"], "p-value", "results/estimates_primary.csv", "scripts/03_primary.py", fmt_p(r["p_raw"]))
            add(f"est.{s}.p_holm", r["p_holm"], "p-value", "results/estimates_primary.csv", "scripts/03_primary.py", fmt_p(r["p_holm"]))
            add(f"est.{s}.n_treat", r["n_treat"], "rows", "results/estimates_primary.csv", "scripts/03_primary.py", fmt_int(r["n_treat"]))
            add(f"est.{s}.n_control", r["n_control"], "rows", "results/estimates_primary.csv", "scripts/03_primary.py", fmt_int(r["n_control"]))
            mean_fmt = fmt_pct if is_bin else fmt_usd
            add(f"est.{s}.mean_treat", r["mean_treat"], "share" if is_bin else "USD per randomized row", "results/estimates_primary.csv", "scripts/03_primary.py", mean_fmt(r["mean_treat"]))
            add(f"est.{s}.mean_control", r["mean_control"], "share" if is_bin else "USD per randomized row", "results/estimates_primary.csv", "scripts/03_primary.py", mean_fmt(r["mean_control"]))
            add(f"est.{s}.method", r["method"], "text", "results/estimates_primary.csv", "scripts/03_primary.py", str(r["method"]))
            add(f"est.{s}.ci_method", r["ci_method"], "text", "results/estimates_primary.csv", "scripts/03_primary.py", str(r["ci_method"]))
            add(f"est.{s}.unit", unit, "text", "results/estimates_primary.csv", "scripts/03_primary.py", unit)

        decomp = read_csv("decomposition.csv")
        for _, r in decomp.iterrows():
            s = arm_slug(r["treatment"])
            o = r["ordering"]
            add(f"decomp.{s}.{o}.total", r["total_difference"], "USD per randomized row", "results/decomposition.csv", "scripts/04_decomposition.py", fmt_usd(r["total_difference"]))
            add(f"decomp.{s}.{o}.conversion_part", r["conversion_part"], "USD per randomized row", "results/decomposition.csv", "scripts/04_decomposition.py", fmt_usd(r["conversion_part"]))
            add(f"decomp.{s}.{o}.basket_part", r["basket_part"], "USD per randomized row", "results/decomposition.csv", "scripts/04_decomposition.py", fmt_usd(r["basket_part"]))
            add(f"decomp.{s}.{o}.conversion_share", r["conversion_share"], "share", "results/decomposition.csv", "scripts/04_decomposition.py", fmt_pct(r["conversion_share"]))
            add(f"decomp.{s}.{o}.basket_share", r["basket_share"], "share", "results/decomposition.csv", "scripts/04_decomposition.py", fmt_pct(r["basket_share"]))
            add(f"decomp.{s}.{o}.residual", r["residual"], "USD per randomized row", "results/decomposition.csv", "scripts/04_decomposition.py", f"{float(r['residual']):.2e}")

        h2h = read_csv("sensitivity_head_to_head.csv")
        for _, r in h2h.iterrows():
            o = r["outcome"]
            is_bin = r["outcome_type"] == "binary"
            fmt_effect = fmt_pp if is_bin else fmt_usd
            unit = "pp" if is_bin else "USD per randomized row"
            add(f"h2h.{o}.diff", r["diff"], unit, "results/sensitivity_head_to_head.csv", "scripts/05_sensitivity.py", fmt_effect(r["diff"]))
            add(f"h2h.{o}.ci", f"[{r['ci_lo']}, {r['ci_hi']}]", unit, "results/sensitivity_head_to_head.csv", "scripts/05_sensitivity.py", f"[{fmt_effect(r['ci_lo'])}, {fmt_effect(r['ci_hi'])}]")
            add(f"h2h.{o}.p_raw", r["p_raw"], "p-value", "results/sensitivity_head_to_head.csv", "scripts/05_sensitivity.py", fmt_p(r["p_raw"]))

        dedup = read_csv("sensitivity_dedup.csv")
        for _, r in dedup.iterrows():
            s = f"{arm_slug(r['treatment'])}_{r['outcome']}"
            is_bin = r["outcome_type"] == "binary"
            fmt_effect = fmt_pp if is_bin else fmt_usd
            unit = "pp" if is_bin else "USD per randomized row"
            add(f"dedup.{s}.diff", r["diff"], unit, "results/sensitivity_dedup.csv", "scripts/05_sensitivity.py", fmt_effect(r["diff"]))
            add(f"dedup.{s}.p_raw", r["p_raw"], "p-value", "results/sensitivity_dedup.csv", "scripts/05_sensitivity.py", fmt_p(r["p_raw"]))
        add("dedup.rows_after", int(dedup["rows_after"].iloc[0]), "rows", "results/sensitivity_dedup.csv", "scripts/05_sensitivity.py", fmt_int(dedup["rows_after"].iloc[0]))
        add("dedup.rows_dropped", int(dedup["rows_dropped"].iloc[0]), "rows", "results/sensitivity_dedup.csv", "scripts/05_sensitivity.py", fmt_int(dedup["rows_dropped"].iloc[0]))

        tail = read_csv("sensitivity_spend_tail.csv")
        for _, r in tail.iterrows():
            sens = r["sensitivity"]
            s = f"{arm_slug(r['treatment'])}_vs_{arm_slug(r['control'])}"
            add(f"tail.{sens}.{s}.diff", r["diff"], "USD per randomized row", "results/sensitivity_spend_tail.csv", "scripts/05_sensitivity.py", fmt_usd(r["diff"]))
            add(f"tail.{sens}.{s}.p_raw", r["p_raw"], "p-value", "results/sensitivity_spend_tail.csv", "scripts/05_sensitivity.py", fmt_p(r["p_raw"]))

        adj = read_csv("sensitivity_adjusted.csv")
        for _, r in adj.iterrows():
            outcome = r["outcome"]
            if r["contrast"].startswith("Mens E-Mail vs Womens"):
                s = f"h2h_{outcome}"
            else:
                t = r["contrast"].split(" vs ")[0]
                s = f"{arm_slug(t)}_{outcome}"
            is_bin = r["outcome_type"] == "binary"
            fmt_effect = fmt_pp if is_bin else fmt_usd
            unit = "pp" if is_bin else "USD per randomized row"
            add(f"adj.{s}.estimate", r["estimate"], unit, "results/sensitivity_adjusted.csv", "scripts/05_sensitivity.py", fmt_effect(r["estimate"]))
            add(f"adj.{s}.ci", f"[{r['ci_lo']}, {r['ci_hi']}]", unit, "results/sensitivity_adjusted.csv", "scripts/05_sensitivity.py", f"[{fmt_effect(r['ci_lo'])}, {fmt_effect(r['ci_hi'])}]")
            add(f"adj.{s}.p_value", r["p_value"], "p-value", "results/sensitivity_adjusted.csv", "scripts/05_sensitivity.py", fmt_p(r["p_value"]))

        perm = read_csv("sensitivity_permutation.csv")
        for _, r in perm.iterrows():
            if r["treatment"] == cfg["head_to_head"]["treatment"] and r["control"] == cfg["head_to_head"]["control"]:
                s = f"h2h_{r['outcome']}"
            else:
                s = f"{arm_slug(r['treatment'])}_{r['outcome']}"
            add(f"perm.{s}.p", r["p_permutation"], "p-value", "results/sensitivity_permutation.csv", "scripts/05_sensitivity.py", fmt_p(r["p_permutation"]))

        optional = read_csv("optional_analyses.csv")
        for _, r in optional.iterrows():
            add(f"opt.{r['analysis']}.status", r["status"], "text", "results/optional_analyses.csv", "scripts/05_sensitivity.py", str(r["status"]))

        add("meta.alpha", cfg["family"]["alpha"], "text", "config/analysis.yaml", "config/analysis.yaml", f"{cfg['family']['alpha']:.2f}")
        add("meta.n_tests", len(cfg["family"]["tests"]), "tests", "config/analysis.yaml", "config/analysis.yaml", fmt_int(len(cfg["family"]["tests"])))
        add("meta.n_permutations", cfg["permutations"], "permutations", "config/analysis.yaml", "config/analysis.yaml", fmt_int(cfg["permutations"]))
        add("meta.seed", cfg["seed"], "seed", "config/analysis.yaml", "config/analysis.yaml", str(cfg["seed"]))

        trace = pd.DataFrame(entries.values())
        write_csv(trace, "traceability.csv")
        context = {k: v["display"] for k, v in entries.items()}
        dump_json(context, "report_context.json")
        log.log(f"PASS: wrote {len(trace)} traceability keys")
    return 0


if __name__ == "__main__":
    sys.exit(main())
