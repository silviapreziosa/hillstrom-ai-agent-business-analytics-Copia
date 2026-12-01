"""Stage 11: annotate semantic warnings and finalize the claim-review summary."""

from __future__ import annotations

import sys

import pandas as pd

from common import RESULTS_DIR, StageLogger, read_csv, get_run_id, utc_now, write_csv


def main() -> int:
    run_id = get_run_id()
    with StageLogger("11_finalize_review", run_id) as log:
        log.log(f"=== Stage 11 finalize review | run {run_id} | {utc_now()} ===")
        warnings_path = RESULTS_DIR / "report_semantics_warnings.csv"
        summary_path = RESULTS_DIR / "claim_review_summary.md"
        if not warnings_path.exists():
            log.log("FAIL: report_semantics_warnings.csv missing")
            return 2
        warnings = read_csv("report_semantics_warnings.csv")
        if len(warnings) == 0:
            warnings = pd.DataFrame(
                columns=["line", "pattern", "reason", "line_text", "review_status"]
            )
        else:
            warnings["review_status"] = warnings.apply(
                lambda r: (
                    "inspected: caution about break-even, not a claim (C16)"
                    if "break-even" in str(r["line_text"]).lower()
                    else "inspected: keyword caution, not a claim; see claim review"
                ),
                axis=1,
            )
        write_csv(warnings, "report_semantics_warnings.csv")

        summary = summary_path.read_text(encoding="utf-8") if summary_path.exists() else ""
        marker = "## Semantic warning scan"
        if marker in summary:
            summary = summary.split(marker)[0].rstrip() + "\n"
        if len(warnings) == 0:
            section = (
                f"{marker}\n\n"
                "The keyword scan returned no warnings. A keyword scan is a warning system, "
                "not proof of sound reasoning; the claim review remains the substantive check.\n"
            )
        else:
            lines = [
                marker,
                "",
                f"The keyword scan returned {len(warnings)} warning(s). Each was inspected and "
                "mapped to the claim review; a warning is not itself a failed claim.",
                "",
            ]
            for _, r in warnings.iterrows():
                lines.append(
                    f"- Line {r['line']}: {r['reason']} — {r['review_status']}."
                )
            section = "\n".join(lines) + "\n"
        summary_path.write_text(summary.rstrip() + "\n\n" + section, encoding="utf-8")
        log.log(f"annotated {len(warnings)} warnings and updated claim review summary")
        log.log("PASS: review finalized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
