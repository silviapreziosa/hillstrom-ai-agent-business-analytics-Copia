"""Stage 01: schema, missingness, duplicates, and data invariants."""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter

import numpy as np
import pandas as pd

from common import (
    RAW_PATH,
    StageLogger,
    dump_json,
    get_run_id,
    load_config,
    read_raw_pandas,
    utc_now,
    write_csv,
)


def strict_csv_audit(path):
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        duplicate_headers = [h for h, c in Counter(header).items() if c > 1]
        rows = 0
        bad_width = 0
        for row in reader:
            rows += 1
            if len(row) != len(header):
                bad_width += 1
    return {
        "header": header,
        "duplicate_headers": duplicate_headers,
        "data_rows": rows,
        "bad_width_rows": bad_width,
    }


def bucket_bounds(label: str):
    if label.endswith("+"):
        match = re.search(r"\$([0-9][0-9,]*(?:\.[0-9]+)?)", label)
        if not match:
            return None
        lower = float(match.group(1).replace(",", ""))
        return lower, np.inf
    nums = re.findall(r"\$([0-9][0-9,]*(?:\.[0-9]+)?)", label)
    if len(nums) != 2:
        return None
    lo, hi = (float(x.replace(",", "")) for x in nums)
    return lo, hi


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    with StageLogger("01_audit", run_id) as log:
        log.log(f"=== Stage 01 audit | run {run_id} | {utc_now()} ===")
        df = read_raw_pandas()
        strict = strict_csv_audit(RAW_PATH)
        log.log(f"pandas shape: {df.shape}; strict csv rows: {strict['data_rows']}")

        # Schema
        schema_rows = []
        for col in df.columns:
            s = df[col]
            row = {
                "column": col,
                "dtype": str(s.dtype),
                "non_null": int(s.notna().sum()),
                "missing": int(s.isna().sum()),
                "missing_share": float(s.isna().mean()),
                "unique": int(s.nunique(dropna=True)),
            }
            if pd.api.types.is_numeric_dtype(s):
                row["min"] = float(s.min())
                row["max"] = float(s.max())
                row["mean"] = float(s.mean())
            else:
                row["top_values"] = json.dumps(
                    s.value_counts(dropna=False).head(10).to_dict(), default=str
                )
            schema_rows.append(row)
        schema = pd.DataFrame(schema_rows)
        write_csv(schema, "audit_schema.csv")

        missing = (
            df.isna()
            .sum()
            .rename("missing")
            .to_frame()
            .assign(missing_share=lambda d: d["missing"] / len(df))
            .reset_index()
            .rename(columns={"index": "column"})
        )
        write_csv(missing, "audit_missing.csv")

        # Duplicates: exact full-row equality only.
        dup_mask = df.duplicated(keep=False)
        group_sizes = df.groupby(list(df.columns), dropna=False).size()
        dup_groups = group_sizes[group_sizes > 1]
        excess = int(df.duplicated().sum())
        by_arm = (
            df.assign(_dup=df.duplicated())
            .groupby(cfg["arms"]["column"])["_dup"]
            .agg(["sum", "count"])
            .reset_index()
            .rename(columns={"sum": "excess_duplicate_rows", "count": "rows"})
        )
        by_arm["excess_share"] = by_arm["excess_duplicate_rows"] / by_arm["rows"]
        write_csv(by_arm, "audit_duplicates_by_arm.csv")
        dup_summary = pd.DataFrame(
            [
                {
                    "rows_in_duplicate_groups": int(dup_mask.sum()),
                    "excess_duplicate_rows": excess,
                    "duplicate_groups": int(len(dup_groups)),
                    "largest_group": int(group_sizes.max()),
                    "duplicate_share_of_rows": excess / len(df),
                }
            ]
        )
        write_csv(dup_summary, "audit_duplicates.csv")

        # Invariants
        inv = []

        def add(name, passed, detail):
            inv.append({"invariant": name, "passed": bool(passed), "detail": str(detail)})

        add(
            "strict_parse_matches_pandas",
            strict["data_rows"] == len(df) and strict["bad_width_rows"] == 0,
            f"strict_rows={strict['data_rows']} pandas_rows={len(df)} bad_width={strict['bad_width_rows']}",
        )
        add(
            "unique_header",
            len(strict["duplicate_headers"]) == 0,
            f"header={strict['header']} duplicates={strict['duplicate_headers']}",
        )
        add(
            "conversion_implies_visit",
            int(((df["conversion"] == 1) & (df["visit"] == 0)).sum()) == 0,
            f"conversion=1 and visit=0: {int(((df['conversion'] == 1) & (df['visit'] == 0)).sum())}",
        )
        add(
            "spend_positive_iff_conversion",
            int(((df["spend"] > 0) != (df["conversion"] == 1)).sum()) == 0,
            f"mismatches: {int(((df['spend'] > 0) != (df['conversion'] == 1)).sum())}",
        )
        add("spend_nonnegative", bool((df["spend"] >= 0).all()), f"min={df['spend'].min()}")
        add(
            "visit_binary",
            set(df["visit"].unique()).issubset({0, 1}),
            f"values={sorted(df['visit'].unique().tolist())}",
        )
        add(
            "conversion_binary",
            set(df["conversion"].unique()).issubset({0, 1}),
            f"values={sorted(df['conversion'].unique().tolist())}",
        )
        add(
            "mens_binary",
            set(df["mens"].unique()).issubset({0, 1}),
            f"values={sorted(df['mens'].unique().tolist())}",
        )
        add(
            "womens_binary",
            set(df["womens"].unique()).issubset({0, 1}),
            f"values={sorted(df['womens'].unique().tolist())}",
        )
        add(
            "newbie_binary",
            set(df["newbie"].unique()).issubset({0, 1}),
            f"values={sorted(df['newbie'].unique().tolist())}",
        )
        add(
            "arm_membership",
            set(df[cfg["arms"]["column"]].unique()).issubset(
                set(cfg["arms"]["treatments"] + [cfg["arms"]["control"]])
            ),
            f"values={sorted(df[cfg['arms']['column']].unique().tolist())}",
        )
        add(
            "zip_values",
            set(df["zip_code"].unique()).issubset({"Urban", "Surburban", "Rural"}),
            f"values={sorted(df['zip_code'].unique().tolist())}",
        )
        add(
            "channel_values",
            set(df["channel"].unique()).issubset({"Web", "Phone", "Multichannel"}),
            f"values={sorted(df['channel'].unique().tolist())}",
        )
        add(
            "recency_range",
            bool(df["recency"].between(1, 12).all()),
            f"min={df['recency'].min()} max={df['recency'].max()}",
        )
        add(
            "history_positive",
            bool((df["history"] > 0).all()),
            f"min={df['history'].min()}",
        )

        bucket_ok = True
        bucket_detail = []
        for label, grp in df.groupby("history_segment"):
            bounds = bucket_bounds(str(label))
            if bounds is None:
                bucket_ok = False
                bucket_detail.append(f"{label}: unparseable")
                continue
            lo, hi = bounds
            in_bucket = (grp["history"] >= lo) & (grp["history"] <= hi)
            if not in_bucket.all():
                bucket_ok = False
            bucket_detail.append(
                f"{label}: [{lo}, {hi}] observed [{grp['history'].min()}, {grp['history'].max()}]"
            )
        add("history_segment_consistent", bucket_ok, "; ".join(bucket_detail))

        inv_df = pd.DataFrame(inv)
        write_csv(inv_df, "audit_invariants.csv")

        summary = {
            "n_rows": int(len(df)),
            "n_columns": int(df.shape[1]),
            "n_missing_cells": int(df.isna().sum().sum()),
            "n_invariants": int(len(inv_df)),
            "n_invariants_failed": int((~inv_df["passed"]).sum()),
            "duplicate_excess_rows": excess,
            "duplicate_groups": int(len(dup_groups)),
            "arm_counts": df[cfg["arms"]["column"]].value_counts().to_dict(),
            "strict_csv": {
                "data_rows": strict["data_rows"],
                "bad_width_rows": strict["bad_width_rows"],
                "duplicate_headers": strict["duplicate_headers"],
            },
            "timestamp_utc": utc_now(),
        }
        dump_json(summary, "audit_summary.json")
        log.log(json.dumps(summary, indent=2, default=str))

        if not inv_df["passed"].all():
            failed = inv_df[~inv_df["passed"]]
            log.log("FAIL: one or more hard invariants failed")
            log.log(failed.to_string(index=False))
            return 3
        log.log("PASS: all data invariants hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
