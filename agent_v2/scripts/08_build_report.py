"""Stage 08: build report.md from section templates and results placeholders."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

from common import (
    PROJECT_ROOT,
    RESULTS_DIR,
    StageLogger,
    dump_json,
    get_run_id,
    utc_now,
    write_csv,
)

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.]+)\s*\}\}")
CLAIM = re.compile(
    r"<!--\s*claim:(C\d+)\s*-->(.*?)(?:<!--\s*/claim\s*-->|(?=<!--\s*claim:)|$)",
    re.DOTALL,
)


def main() -> int:
    run_id = get_run_id()
    with StageLogger("08_build_report", run_id) as log:
        log.log(f"=== Stage 08 build report | run {run_id} | {utc_now()} ===")
        context_path = RESULTS_DIR / "report_context.json"
        if not context_path.exists():
            log.log("FAIL: report_context.json missing; run stage 06 first")
            return 2
        with open(context_path, encoding="utf-8") as fh:
            context = json.load(fh)

        sections_dir = PROJECT_ROOT / "report" / "sections"
        section_files = sorted(sections_dir.glob("*.md"))
        if not section_files:
            log.log("FAIL: no report sections found")
            return 2

        missing = {}
        used = []
        rendered_sections = []
        for path in section_files:
            text = path.read_text(encoding="utf-8")

            def replace(match):
                key = match.group(1)
                if key not in context:
                    missing.setdefault(key, []).append(path.name)
                    return match.group(0)
                used.append({"key": key, "section": path.stem})
                return context[key]

            rendered = PLACEHOLDER.sub(replace, text)
            rendered_sections.append(rendered)

        if missing:
            log.log("FAIL: unresolved placeholders")
            for key, files in sorted(missing.items()):
                log.log(f"  {key}: {files}")
            return 3

        report_text = "\n\n".join(rendered_sections).strip() + "\n"
        if "{{" in report_text or "}}" in report_text:
            log.log("FAIL: placeholder-like tokens remain after substitution")
            return 3

        report_path = PROJECT_ROOT / "report.md"
        report_path.write_text(report_text, encoding="utf-8")
        log.log(f"wrote {report_path} ({len(report_text)} chars)")

        used_df = pd.DataFrame(used).drop_duplicates()
        write_csv(used_df, "report_used_keys.csv")
        write_csv(
            pd.DataFrame(
                [
                    {
                        "key": u["key"],
                        "rendered": context[u["key"]],
                        "section": u["section"],
                    }
                    for _, u in used_df.iterrows()
                ]
            ),
            "report_values.csv",
        )

        # Update traceability report_location.
        trace_path = RESULTS_DIR / "traceability.csv"
        trace = pd.read_csv(trace_path)
        locations = {}
        for _, u in used_df.iterrows():
            locations.setdefault(u["key"], []).append(u["section"])
        trace["report_location"] = trace["key"].map(
            lambda k: ";".join(sorted(set(locations.get(k, []))))
        )
        trace.to_csv(trace_path, index=False)
        unused = sorted(set(trace["key"]) - set(locations))
        log.log(f"traceability: {len(locations)} keys used, {len(unused)} unused")

        # Extract tagged claims.
        claims = []
        for match in CLAIM.finditer(report_text):
            claims.append(
                {
                    "claim_id": match.group(1),
                    "original_claim": " ".join(match.group(2).split()),
                }
            )
        if not claims:
            log.log("FAIL: no tagged claims found in report")
            return 4
        claims_df = pd.DataFrame(claims)
        write_csv(claims_df, "claims_extracted.csv")
        log.log(f"extracted {len(claims_df)} tagged claims")

        dump_json(
            {
                "run_id": run_id,
                "timestamp_utc": utc_now(),
                "n_sections": len(section_files),
                "n_keys_used": int(len(used_df)),
                "n_unused_keys": len(unused),
                "n_claims": int(len(claims_df)),
                "report_chars": len(report_text),
                "report_sha256": __import__("hashlib").sha256(report_text.encode()).hexdigest(),
            },
            "report_build_manifest.json",
        )
        log.log("PASS: report built; claims extracted; traceability updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
