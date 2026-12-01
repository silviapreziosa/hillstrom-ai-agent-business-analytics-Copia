"""Mandatory verification gate for actual analysis outputs.

Usage:
    python3 checks/run_all_checks.py --mode analysis
    python3 checks/run_all_checks.py --mode full

Analysis mode runs every check that does not require the final report and
marks report/claim checks PENDING. Full mode requires all checks and is the
completion gate. PENDING is never treated as PASS.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "checks"))

from common import load_config, sha256_file, utc_now  # noqa: E402
from check_counts import check_count_conservation, check_duplicate_accounting  # noqa: E402
from check_decomposition import (  # noqa: E402
    expected_parts,
    verify_decomposition_ordering,
)
from check_intervals import check_containment_claim, check_interval, check_rounding  # noqa: E402
from check_semantics import check_report_numerals, scan_warnings  # noqa: E402
from check_units import check_percentage_points, check_reported_pp  # noqa: E402
from negative_controls import run_negative_controls  # noqa: E402
from registry import EXPECTED_COUNT, REQUIRED_IDS  # noqa: E402

RESULTS = ROOT / "results"
LOGS = ROOT / "logs"
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
REPORT = ROOT / "report.md"
Z = 1.959963984540054


class Collector:
    def __init__(self, mode):
        self.mode = mode
        self.records = []
        self.executed = set()

    def record(self, check_id, passed, detail, evidence=""):
        status = "PASS" if passed else "FAIL"
        if passed is None:
            status = "PENDING"
        self.records.append(
            {
                "check_id": check_id,
                "status": status,
                "detail": str(detail),
                "evidence": str(evidence),
                "timestamp_utc": utc_now(),
            }
        )
        if status != "PENDING":
            self.executed.add(check_id)

    def run(self, check_id, fn):
        try:
            result = fn()
            if result is None:
                return
            passed, detail, evidence = result
            self.record(check_id, passed, detail, evidence)
        except Exception as exc:
            self.record(
                check_id,
                False,
                f"EXCEPTION {type(exc).__name__}: {exc}",
                "see verification traceback in log",
            )


def load_raw_independent():
    with open(RAW, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        idx = {name: i for i, name in enumerate(header)}
        seg, visit, conv, spend = [], [], [], []
        for row in reader:
            seg.append(row[idx["segment"]])
            visit.append(int(row[idx["visit"]]))
            conv.append(int(row[idx["conversion"]]))
            spend.append(float(row[idx["spend"]]))
    return {
        "segment": np.array(seg, dtype=object),
        "visit": np.array(visit, dtype=float),
        "conversion": np.array(conv, dtype=float),
        "spend": np.array(spend, dtype=float),
    }


def arm_stats_independent(data, arms):
    out = {}
    for arm in arms:
        mask = data["segment"] == arm
        n = int(mask.sum())
        cv = int(data["visit"][mask].sum())
        cc = int(data["conversion"][mask].sum())
        ss = float(data["spend"][mask].sum())
        out[arm] = {
            "n": n,
            "visit_count": cv,
            "conversion_count": cc,
            "spend_sum": ss,
            "visit_rate": cv / n,
            "conversion_rate": cc / n,
            "mean_spend": ss / n,
            "mean_spend_among_converters": (
                float(data["spend"][mask & (data["conversion"] == 1)].mean())
                if cc > 0
                else float("nan")
            ),
        }
    return out


def wilson(k, n, z=Z):
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return center - half, center + half


def newcombe(k1, n1, k0, n0, z=Z):
    p1, p0 = k1 / n1, k0 / n0
    l1, u1 = wilson(k1, n1, z)
    l0, u0 = wilson(k0, n0, z)
    lo = (p1 - p0) - math.sqrt((p1 - l1) ** 2 + (u0 - p0) ** 2)
    hi = (p1 - p0) + math.sqrt((u1 - p1) ** 2 + (p0 - l0) ** 2)
    return lo, hi


def z_test(k1, n1, k0, n0):
    p1, p0 = k1 / n1, k0 / n0
    rd = p1 - p0
    pool = (k1 + k0) / (n1 + n0)
    se0 = math.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n0))
    z = rd / se0 if se0 > 0 else float("nan")
    p = 2 * stats.norm.sf(abs(z))
    return rd, p


def welch_independent(y1, y0):
    n1, n0 = len(y1), len(y0)
    m1, m0 = float(np.mean(y1)), float(np.mean(y0))
    v1 = float(np.var(y1, ddof=1))
    v0 = float(np.var(y0, ddof=1))
    diff = m1 - m0
    se = math.sqrt(v1 / n1 + v0 / n0)
    df = (v1 / n1 + v0 / n0) ** 2 / (
        (v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1)
    )
    tcrit = stats.t.ppf(0.975, df)
    p = 2 * stats.t.sf(abs(diff / se), df)
    return {
        "mean_treat": m1,
        "mean_control": m0,
        "diff": diff,
        "se": se,
        "df": df,
        "p": p,
        "ci_lo": diff - tcrit * se,
        "ci_hi": diff + tcrit * se,
    }


def manual_holm(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p, kind="mergesort")
    out = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        out[idx] = min(1.0, running)
    return out


def parse_report_table(text):
    rows = []
    outcomes = {"visit", "conversion", "spend"}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 4:
            continue
        if cells[1].lower() not in outcomes:
            continue
        contrast = cells[0]
        outcome = cells[1].lower()
        treatment = None
        control = None
        if "Mens E-Mail" in contrast and "No E-Mail" in contrast:
            treatment, control = "Mens E-Mail", "No E-Mail"
        elif "Womens E-Mail" in contrast and "No E-Mail" in contrast:
            treatment, control = "Womens E-Mail", "No E-Mail"
        elif "Mens E-Mail" in contrast and "Womens E-Mail" in contrast:
            treatment, control = "Mens E-Mail", "Womens E-Mail"
        if treatment is None:
            continue
        est_match = re.search(r"(-?\d+(?:\.\d+)?)\s*(pp|USD)", cells[2])
        ci_matches = re.findall(r"(-?\d+(?:\.\d+)?)\s*(pp|USD)", cells[3])
        if not est_match or len(ci_matches) != 2:
            continue
        rows.append(
            {
                "contrast": contrast,
                "outcome": outcome,
                "treatment": treatment,
                "control": control,
                "estimate": float(est_match.group(1)),
                "estimate_unit": est_match.group(2),
                "ci_lo": float(ci_matches[0][0]),
                "ci_lo_unit": ci_matches[0][1],
                "ci_hi": float(ci_matches[1][0]),
                "ci_hi_unit": ci_matches[1][1],
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["analysis", "full"], default="full")
    args = parser.parse_args()
    mode = args.mode
    cfg = load_config()
    results = RESULTS
    report_text = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    context = {}
    if (results / "report_context.json").exists():
        with open(results / "report_context.json", encoding="utf-8") as fh:
            context = json.load(fh)

    col = Collector(mode)
    data = load_raw_independent()
    arms = [cfg["arms"]["control"]] + cfg["arms"]["treatments"]
    ind = arm_stats_independent(data, arms)
    tests = cfg["family"]["tests"]

    # ---------------------------------------------------------------- input
    def c_raw_hash():
        current = sha256_file(RAW)
        expected = cfg["dataset"]["sha256"]
        if current != expected:
            return False, f"current {current} != config {expected}", str(RAW)
        return True, f"hash matches {current}", str(RAW)

    col.run("input.raw_hash_matches", c_raw_hash)

    # ---------------------------------------------------------------- audit
    def c_row_count():
        with open(RAW, "r", encoding="utf-8", newline="") as fh:
            rows = sum(1 for _ in fh) - 1
        if rows != len(data["segment"]):
            return False, f"csv rows {rows} != parsed {len(data['segment'])}", ""
        check_count_conservation({arm: ind[arm]["n"] for arm in arms}, rows)
        return True, f"rows={rows}; arm partition conserves", "results/arm_counts.csv"

    col.run("audit.row_count_reconciles", c_row_count)

    def c_invariants():
        inv = pd.read_csv(results / "audit_invariants.csv")
        bad = inv[~inv["passed"]]
        if len(bad):
            return False, f"{len(bad)} invariants failed: {bad['invariant'].tolist()}", "results/audit_invariants.csv"
        return True, f"all {len(inv)} invariants passed", "results/audit_invariants.csv"

    col.run("audit.invariants_all_pass", c_invariants)

    def c_dups():
        dup = pd.read_csv(results / "audit_duplicates.csv").iloc[0]
        unique_rows = len(data["segment"]) - int(dup["excess_duplicate_rows"])
        check_duplicate_accounting(
            len(data["segment"]), int(dup["excess_duplicate_rows"]), unique_rows
        )
        return True, f"rows={len(data['segment'])} unique={unique_rows} excess={int(dup['excess_duplicate_rows'])}", "results/audit_duplicates.csv"

    col.run("audit.duplicates_account", c_dups)

    # ------------------------------------------- independent arm statistics
    def c_arm_counts():
        pub = pd.read_csv(results / "arm_counts.csv").set_index("arm")
        diffs = []
        for arm in arms:
            for field in ("n", "visit_count", "conversion_count"):
                diffs.append(abs(float(pub.loc[arm, field]) - float(ind[arm][field])))
            for field in ("spend_sum", "mean_spend", "visit_rate", "conversion_rate"):
                diffs.append(abs(float(pub.loc[arm, field]) - float(ind[arm][field])))
        worst = max(diffs)
        if worst > 1e-9:
            return False, f"max abs diff {worst}", "results/arm_counts.csv"
        return True, f"max abs diff {worst:.2e}", "results/arm_counts.csv"

    col.run("independent.arm_counts", c_arm_counts)

    # ------------------------------------------- independent primary estimates
    est = pd.read_csv(results / "estimates_primary.csv")
    ind_est = {}
    for i, spec in enumerate(tests, start=1):
        t, c, o = spec["treatment"], spec["control"], spec["outcome"]
        meta = cfg["outcomes"][o]
        mask_t = data["segment"] == t
        mask_c = data["segment"] == c
        if meta["type"] == "binary":
            k1, n1 = int(data["conversion" if o == "conversion" else "visit"][mask_t].sum()), int(mask_t.sum())
            k0, n0 = int(data["conversion" if o == "conversion" else "visit"][mask_c].sum()), int(mask_c.sum())
            rd, p = z_test(k1, n1, k0, n0)
            lo, hi = newcombe(k1, n1, k0, n0)
            ind_est[f"T{i:02d}"] = {
                "diff": 100 * rd,
                "ci_lo": 100 * lo,
                "ci_hi": 100 * hi,
                "p": p,
                "se": 100 * math.sqrt((k1 / n1) * (1 - k1 / n1) / n1 + (k0 / n0) * (1 - k0 / n0) / n0),
            }
        else:
            y1 = data["spend"][mask_t]
            y0 = data["spend"][mask_c]
            r = welch_independent(y1, y0)
            ind_est[f"T{i:02d}"] = {
                "diff": r["diff"],
                "ci_lo": r["ci_lo"],
                "ci_hi": r["ci_hi"],
                "p": r["p"],
                "se": r["se"],
            }

    def c_primary():
        diffs = []
        for _, r in est.iterrows():
            ie = ind_est[r["test_id"]]
            diffs.append(abs(float(r["diff"]) - ie["diff"]))
            diffs.append(abs(float(r["ci_lo"]) - ie["ci_lo"]))
            diffs.append(abs(float(r["ci_hi"]) - ie["ci_hi"]))
            diffs.append(abs(float(r["p_raw"]) - ie["p"]))
            diffs.append(abs(float(r["se"]) - ie["se"]))
        worst = max(diffs)
        if worst > 1e-7:
            return False, f"max abs diff {worst}", "results/estimates_primary.csv"
        return True, f"all six tests match independent path; max abs diff {worst:.2e}", "results/estimates_primary.csv"

    col.run("independent.primary_estimates", c_primary)

    def c_holm():
        pub = est.sort_values("test_id")["p_holm"].to_numpy()
        manual = manual_holm(est.sort_values("test_id")["p_raw"].to_numpy())
        from statsmodels.stats.multitest import multipletests

        sm = multipletests(est.sort_values("test_id")["p_raw"].to_numpy(), method="holm")[1]
        worst = max(float(np.max(np.abs(pub - manual))), float(np.max(np.abs(pub - sm))))
        if worst > 1e-12:
            return False, f"max abs diff {worst}", "results/estimates_primary.csv"
        return True, f"manual and statsmodels Holm agree; max abs diff {worst:.2e}", "results/estimates_primary.csv"

    col.run("independent.holm", c_holm)

    # ------------------------------------------- independent decomposition
    def c_ind_decomp():
        pub = pd.read_csv(results / "decomposition.csv")
        worst = 0.0
        for _, r in pub.iterrows():
            t, c = r["treatment"], r["control"]
            p1, p0 = ind[t]["conversion_rate"], ind[c]["conversion_rate"]
            m1, m0 = ind[t]["mean_spend_among_converters"], ind[c]["mean_spend_among_converters"]
            total = ind[t]["mean_spend"] - ind[c]["mean_spend"]
            worst = max(worst, abs(total - (p1 * m1 - p0 * m0)))
            worst = max(worst, abs(total - float(r["total_difference"])))
        if worst > 1e-9:
            return False, f"max abs diff {worst}", "results/decomposition.csv"
        return True, f"identity and totals match independent arm sums; max abs diff {worst:.2e}", "results/decomposition.csv"

    col.run("independent.decomposition", c_ind_decomp)

    # -------------------------------------------------------- unit checks CSV
    def c_csv_pp():
        failures = []
        for _, r in est[est["outcome_type"] == "binary"].iterrows():
            t, c = r["treatment"], r["control"]
            meta = cfg["outcomes"][r["outcome"]]
            k1 = ind[t]["visit_count"] if r["outcome"] == "visit" else ind[t]["conversion_count"]
            k0 = ind[c]["visit_count"] if r["outcome"] == "visit" else ind[c]["conversion_count"]
            rd = k1 / ind[t]["n"] - k0 / ind[c]["n"]
            try:
                if r["unit"] != "pp":
                    raise AssertionError(f"unit is {r['unit']}, expected pp")
                check_percentage_points(rd, float(r["diff"]), tolerance=1e-6)
            except Exception as exc:
                failures.append(f"{r['test_id']}: {exc}")
        if failures:
            return False, "; ".join(failures), "results/estimates_primary.csv"
        return True, "all binary CSV effects are correctly scaled pp", "results/estimates_primary.csv"

    col.run("units.csv_primary_pp", c_csv_pp)

    def c_csv_ci_pp():
        failures = []
        for _, r in est[est["outcome_type"] == "binary"].iterrows():
            t, c = r["treatment"], r["control"]
            k1 = ind[t]["visit_count"] if r["outcome"] == "visit" else ind[t]["conversion_count"]
            k0 = ind[c]["visit_count"] if r["outcome"] == "visit" else ind[c]["conversion_count"]
            lo, hi = newcombe(k1, ind[t]["n"], k0, ind[c]["n"])
            for name, actual, expected in (
                ("lo", float(r["ci_lo"]), 100 * lo),
                ("hi", float(r["ci_hi"]), 100 * hi),
            ):
                if abs(actual - expected) > 1e-6:
                    failures.append(f"{r['test_id']} {name}: {actual} vs {expected}")
        if failures:
            return False, "; ".join(failures), "results/estimates_primary.csv"
        return True, "all binary CSV CI endpoints are correctly scaled pp", "results/estimates_primary.csv"

    col.run("units.csv_ci_pp", c_csv_ci_pp)

    # ------------------------------------------------------ decomposition checks
    def c_ordering(ordering):
        pub = pd.read_csv(results / "decomposition.csv")
        pub = pub[pub["ordering"] == ordering]
        worst = 0.0
        for _, r in pub.iterrows():
            verify_decomposition_ordering(
                float(r["p_control"]),
                float(r["p_treat"]),
                float(r["m_control"]),
                float(r["m_treat"]),
                float(r["conversion_part"]),
                float(r["basket_part"]),
                ordering,
                total=float(r["total_difference"]),
            )
            worst = max(worst, abs(float(r["residual"])))
        return True, f"all rows verified; max residual {worst:.2e}", "results/decomposition.csv"

    col.run("decomposition.ordering_a", lambda: c_ordering("A"))
    col.run("decomposition.ordering_b", lambda: c_ordering("B"))

    def c_published_components():
        pub = pd.read_csv(results / "decomposition.csv")
        worst = 0.0
        for _, r in pub.iterrows():
            t, c = r["treatment"], r["control"]
            p1, p0 = ind[t]["conversion_rate"], ind[c]["conversion_rate"]
            m1, m0 = ind[t]["mean_spend_among_converters"], ind[c]["mean_spend_among_converters"]
            cc, bb = expected_parts(p0, p1, m0, m1, r["ordering"])
            worst = max(worst, abs(float(r["conversion_part"]) - cc), abs(float(r["basket_part"]) - bb))
        if worst > 1e-9:
            return False, f"max abs diff {worst}", "results/decomposition.csv"
        return True, f"published components match raw arm statistics; max abs diff {worst:.2e}", "results/decomposition.csv"

    col.run("decomposition.published_components", c_published_components)

    def c_shares():
        pub = pd.read_csv(results / "decomposition.csv")
        worst = 0.0
        for _, r in pub.iterrows():
            total = float(r["total_difference"])
            if total == 0:
                continue
            cs = float(r["conversion_part"]) / total
            bs = float(r["basket_part"]) / total
            worst = max(worst, abs(cs - float(r["conversion_share"])), abs(bs - float(r["basket_share"])))
            worst = max(worst, abs(cs + bs - 1.0))
        if worst > 1e-9:
            return False, f"max abs diff {worst}", "results/decomposition.csv"
        return True, f"shares sum to one and match parts; max abs diff {worst:.2e}", "results/decomposition.csv"

    col.run("decomposition.shares", c_shares)

    # --------------------------------------------------------------- intervals
    def c_bracketed():
        for _, r in est.iterrows():
            check_interval(float(r["ci_lo"]), float(r["diff"]), float(r["ci_hi"]), r["test_id"])
        return True, "all six estimates lie within their CIs", "results/estimates_primary.csv"

    col.run("intervals.primary_bracketed", c_bracketed)

    def c_holm_monotone():
        bad = est[est["p_holm"] + 1e-12 < est["p_raw"]]
        if len(bad):
            return False, f"adjusted < raw for {bad['test_id'].tolist()}", "results/estimates_primary.csv"
        return True, "all Holm-adjusted p >= raw p", "results/estimates_primary.csv"

    col.run("intervals.holm_monotone", c_holm_monotone)

    # ------------------------------------------------------------- report checks
    def pending_if_analysis(check_id):
        if mode == "analysis":
            col.record(check_id, None, "PENDING: requires final report and claim review", "")
            return True
        return False

    def c_report_pp():
        if pending_if_analysis("units.report_primary_pp"):
            return None
        if not report_text:
            return False, "report.md missing", ""
        parsed = parse_report_table(report_text)
        failures = []
        seen = set()
        for row in parsed:
            key = (row["treatment"], row["outcome"])
            seen.add(key)
            outcome = row["outcome"]
            t, c = row["treatment"], row["control"]
            if cfg["outcomes"][outcome]["type"] != "binary":
                continue
            k1 = ind[t]["visit_count"] if outcome == "visit" else ind[t]["conversion_count"]
            k0 = ind[c]["visit_count"] if outcome == "visit" else ind[c]["conversion_count"]
            rd = k1 / ind[t]["n"] - k0 / ind[c]["n"]
            try:
                if row["estimate_unit"] != "pp":
                    raise AssertionError(f"unit {row['estimate_unit']} != pp")
                check_percentage_points(rd, row["estimate"], tolerance=0.00051)
            except Exception as exc:
                failures.append(f"{t}/{outcome}: {exc}")
        expected = {(t, o) for t in cfg["arms"]["treatments"] for o in cfg["outcomes"]}
        missing = expected - seen
        if missing:
            failures.append(f"missing report rows: {sorted(missing)}")
        if failures:
            return False, "; ".join(failures), "report.md"
        return True, "report binary effects match independently recomputed pp values", "report.md"

    col.run("units.report_primary_pp", c_report_pp)

    def c_report_ci():
        if pending_if_analysis("units.report_ci_pp"):
            return None
        if not report_text:
            return False, "report.md missing", ""
        parsed = parse_report_table(report_text)
        failures = []
        for row in parsed:
            outcome = row["outcome"]
            t, c = row["treatment"], row["control"]
            if cfg["outcomes"][outcome]["type"] == "binary":
                k1 = ind[t]["visit_count"] if outcome == "visit" else ind[t]["conversion_count"]
                k0 = ind[c]["visit_count"] if outcome == "visit" else ind[c]["conversion_count"]
                lo, hi = newcombe(k1, ind[t]["n"], k0, ind[c]["n"])
                lo, hi = 100 * lo, 100 * hi
                unit = "pp"
            else:
                r = welch_independent(data["spend"][data["segment"] == t], data["spend"][data["segment"] == c])
                lo, hi = r["ci_lo"], r["ci_hi"]
                unit = "USD"
            for name, actual, expected, actual_unit in (
                ("lo", row["ci_lo"], lo, row["ci_lo_unit"]),
                ("hi", row["ci_hi"], hi, row["ci_hi_unit"]),
            ):
                if actual_unit != unit:
                    failures.append(f"{t}/{outcome} {name}: unit {actual_unit} != {unit}")
                if abs(actual - expected) > 0.00051:
                    failures.append(f"{t}/{outcome} {name}: {actual} vs {expected}")
        if failures:
            return False, "; ".join(failures), "report.md"
        return True, "report CI endpoints match independently recomputed values and units", "report.md"

    col.run("units.report_ci_pp", c_report_ci)

    def c_report_rounding():
        if pending_if_analysis("intervals.report_rounding"):
            return None
        if not report_text:
            return False, "report.md missing", ""
        parsed = parse_report_table(report_text)
        est_map = {
            (r["treatment"], r["control"], r["outcome"]): r for _, r in est.iterrows()
        }
        h2h = pd.read_csv(results / "sensitivity_head_to_head.csv")
        for _, r in h2h.iterrows():
            est_map[(r["treatment"], r["control"], r["outcome"])] = r
        failures = []
        for row in parsed:
            src = est_map.get((row["treatment"], row["control"], row["outcome"]))
            if src is None:
                failures.append(f"no source row for {row['treatment']}/{row['control']}/{row['outcome']}")
                continue
            try:
                check_rounding(row["estimate"], float(src["diff"]), 3, f"{row['treatment']}/{row['outcome']} estimate")
                check_rounding(row["ci_lo"], float(src["ci_lo"]), 3, f"{row['treatment']}/{row['outcome']} ci_lo")
                check_rounding(row["ci_hi"], float(src["ci_hi"]), 3, f"{row['treatment']}/{row['outcome']} ci_hi")
            except Exception as exc:
                failures.append(str(exc))
        if failures:
            return False, "; ".join(failures), "report.md"
        return True, "report values reconcile to CSV at 3 decimals", "report.md"

    col.run("intervals.report_rounding", c_report_rounding)

    def c_no_placeholders():
        if pending_if_analysis("report.no_placeholders"):
            return None
        if "{{" in report_text or "}}" in report_text:
            return False, "unresolved placeholders present", "report.md"
        return True, "no unresolved placeholders", "report.md"

    col.run("report.no_placeholders", c_no_placeholders)

    def c_numerals():
        if pending_if_analysis("report.numerals_traceable"):
            return None
        if not report_text:
            return False, "report.md missing", ""
        allow = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 95, 0.05, 10000]
        check_report_numerals(report_text, context.values(), structural_allowlist=allow)
        return True, "every report numeral traces to context or allowed structural constant", "report.md"

    col.run("report.numerals_traceable", c_numerals)

    def c_traceability():
        if pending_if_analysis("report.traceability_keys"):
            return None
        trace = pd.read_csv(results / "traceability.csv")
        used_path = results / "report_used_keys.csv"
        if not used_path.exists():
            return False, "report_used_keys.csv missing", str(used_path)
        used = pd.read_csv(used_path)
        missing = set(used["key"]) - set(trace["key"])
        if missing:
            return False, f"used keys missing from traceability: {sorted(missing)[:10]}", str(used_path)
        bad_sources = []
        for _, r in trace.iterrows():
            if not (ROOT / r["source_file"]).exists():
                bad_sources.append(r["source_file"])
            if not (ROOT / r["generating_script"]).exists():
                bad_sources.append(r["generating_script"])
        if bad_sources:
            return False, f"missing sources: {sorted(set(bad_sources))[:10]}", "results/traceability.csv"
        return True, f"{len(used)} used keys, all sourced", "results/traceability.csv"

    col.run("report.traceability_keys", c_traceability)

    # ---------------------------------------------------------------- claims
    def c_claims_reviewed():
        if pending_if_analysis("claims.all_reviewed"):
            return None
        ext_path = results / "claims_extracted.csv"
        rev_path = results / "claim_review.csv"
        if not ext_path.exists() or not rev_path.exists():
            return False, "claims_extracted.csv or claim_review.csv missing", ""
        ext = pd.read_csv(ext_path)
        rev = pd.read_csv(rev_path)
        required = {
            "claim_id", "original_claim", "supporting_file", "claim_type",
            "assumptions", "verdict", "explanation", "corrected_claim",
        }
        missing_cols = required - set(rev.columns)
        if missing_cols:
            return False, f"claim_review missing columns: {sorted(missing_cols)}", str(rev_path)
        missing = set(ext["claim_id"]) - set(rev["claim_id"])
        if missing:
            return False, f"unreviewed claims: {sorted(missing)}", str(rev_path)
        return True, f"{len(rev)} claims reviewed", str(rev_path)

    col.run("claims.all_reviewed", c_claims_reviewed)

    def c_claims_fail():
        if pending_if_analysis("claims.no_unresolved_fail"):
            return None
        rev_path = results / "claim_review.csv"
        if not rev_path.exists():
            return False, "claim_review.csv missing", ""
        rev = pd.read_csv(rev_path)
        bad = rev[rev["verdict"].str.upper() == "FAIL"]
        if len(bad):
            return False, f"{len(bad)} FAIL verdicts: {bad['claim_id'].tolist()}", str(rev_path)
        uncertain = rev[rev["verdict"].str.upper() == "UNCERTAIN"]
        summary = results / "claim_review_summary.md"
        if len(uncertain) and not summary.exists():
            return False, f"{len(uncertain)} UNCERTAIN verdicts but no summary", str(rev_path)
        return True, f"no FAIL; {len(uncertain)} UNCERTAIN disclosed", str(rev_path)

    col.run("claims.no_unresolved_fail", c_claims_fail)

    # -------------------------------------------------------------- semantics
    def c_warnings():
        if pending_if_analysis("semantics.warning_scan"):
            return None
        if not report_text:
            return False, "report.md missing", ""
        hits = scan_warnings(report_text)
        out = pd.DataFrame(
            [
                {
                    "line": h[0],
                    "pattern": h[1],
                    "reason": h[2],
                    "line_text": h[3],
                    "review_status": "pending inspection",
                }
                for h in hits
            ]
        )
        out.to_csv(results / "report_semantics_warnings.csv", index=False)
        return True, f"scan executed; {len(hits)} warnings saved for inspection", "results/report_semantics_warnings.csv"

    col.run("semantics.warning_scan", c_warnings)

    # ------------------------------------------------------- negative controls
    neg = run_negative_controls(
        results, REPORT, context.values(), include_report=(mode == "full")
    )
    for rec in neg:
        if rec["check_id"] in REQUIRED_IDS:
            col.record(rec["check_id"], rec["passed"], rec["detail"], rec["evidence"])

    # --------------------------------------------------------- expected count
    if mode == "full":
        required_before_gate = set(REQUIRED_IDS) - {"gate.expected_count"}
        executed = {r["check_id"] for r in col.records if r["status"] == "PASS"}
        failed = {r["check_id"] for r in col.records if r["status"] == "FAIL"}
        missing = required_before_gate - (executed | failed)
        if missing:
            col.record("gate.expected_count", False, f"required checks never executed: {sorted(missing)}", "")
        elif len(required_before_gate) + 1 != EXPECTED_COUNT:
            col.record("gate.expected_count", False, f"registry count mismatch: {EXPECTED_COUNT}", "checks/registry.py")
        else:
            col.record(
                "gate.expected_count",
                True,
                f"all {EXPECTED_COUNT} required checks executed",
                "checks/registry.py",
            )

    # ------------------------------------------------------------- outputs
    df = pd.DataFrame(col.records)
    out_name = "verification_results.csv" if mode == "full" else "verification_analysis.csv"
    df.to_csv(results / out_name, index=False)
    summary = {
        "mode": mode,
        "timestamp_utc": utc_now(),
        "n_checks": len(df),
        "n_pass": int((df["status"] == "PASS").sum()),
        "n_fail": int((df["status"] == "FAIL").sum()),
        "n_pending": int((df["status"] == "PENDING").sum()),
        "failures": df[df["status"] == "FAIL"][["check_id", "detail"]].to_dict(orient="records"),
        "final_gate": mode == "full" and int((df["status"] == "FAIL").sum()) == 0,
    }
    run_id = __import__("os").environ.get("RUN_ID", "adhoc")
    log_dir = LOGS / f"run_{run_id}"
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / f"verification_{mode}.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))
    return 0 if summary["final_gate"] or mode == "analysis" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(2)
