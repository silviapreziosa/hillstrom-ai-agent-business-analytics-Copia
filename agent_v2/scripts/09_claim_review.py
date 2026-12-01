"""Stage 09: join extracted report claims with authored verdicts."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

from common import PROJECT_ROOT, RESULTS_DIR, StageLogger, get_run_id, utc_now, write_csv

ALLOWED_TYPES = {"Descriptive", "Associational", "Causal", "Speculative"}
ALLOWED_VERDICTS = {"PASS", "FAIL", "UNCERTAIN"}
REQUIRED_FIELDS = [
    "claim_id",
    "original_claim",
    "supporting_file",
    "claim_type",
    "assumptions",
    "verdict",
    "explanation",
    "corrected_claim",
]


def main() -> int:
    run_id = get_run_id()
    with StageLogger("09_claim_review", run_id) as log:
        log.log(f"=== Stage 09 claim review | run {run_id} | {utc_now()} ===")
        extracted_path = RESULTS_DIR / "claims_extracted.csv"
        verdicts_path = PROJECT_ROOT / "review" / "claim_verdicts.yaml"
        if not extracted_path.exists():
            log.log("FAIL: claims_extracted.csv missing; run stage 08")
            return 2
        if not verdicts_path.exists():
            log.log("FAIL: review/claim_verdicts.yaml missing")
            return 2

        extracted = pd.read_csv(extracted_path).set_index("claim_id")
        with open(verdicts_path, encoding="utf-8") as fh:
            verdicts = yaml.safe_load(fh)["claims"]

        missing = set(extracted.index) - {v["id"] for v in verdicts}
        extra = {v["id"] for v in verdicts} - set(extracted.index)
        if missing or extra:
            log.log(f"FAIL: missing verdicts {sorted(missing)}; extra verdicts {sorted(extra)}")
            return 3

        rows = []
        for v in verdicts:
            cid = v["id"]
            if v["claim_type"] not in ALLOWED_TYPES:
                log.log(f"FAIL: {cid} invalid claim_type {v['claim_type']}")
                return 4
            if v["verdict"].upper() not in ALLOWED_VERDICTS:
                log.log(f"FAIL: {cid} invalid verdict {v['verdict']}")
                return 4
            for path_text in str(v["supporting_file"]).split(";"):
                rel = path_text.strip()
                if rel and not (PROJECT_ROOT / rel).exists():
                    log.log(f"FAIL: {cid} supporting path missing: {rel}")
                    return 5
            rows.append(
                {
                    "claim_id": cid,
                    "original_claim": extracted.loc[cid, "original_claim"],
                    "supporting_file": v["supporting_file"],
                    "claim_type": v["claim_type"],
                    "assumptions": v["assumptions"],
                    "verdict": v["verdict"].upper(),
                    "explanation": v["explanation"],
                    "corrected_claim": v["corrected_claim"],
                }
            )

        review = pd.DataFrame(rows, columns=REQUIRED_FIELDS)
        write_csv(review, "claim_review.csv")

        counts = review["verdict"].value_counts().to_dict()
        corrections = review[review["verdict"] == "FAIL"]
        uncertain = review[review["verdict"] == "UNCERTAIN"]
        summary = [
            "# Claim Review Summary",
            "",
            f"Total claims reviewed: {len(review)}",
            f"PASS: {counts.get('PASS', 0)}",
            f"FAIL: {counts.get('FAIL', 0)}",
            f"UNCERTAIN: {counts.get('UNCERTAIN', 0)}",
            "",
            "## Corrections made",
            "",
            (
                "None. All claims passed the authored review without rewording."
                if len(corrections) == 0
                else "\n".join(
                    f"- {r.claim_id}: {r.corrected_claim}" for _, r in corrections.iterrows()
                )
            ),
            "",
            "## Remaining limitations",
            "",
            "- This is agent self-review plus a separate AI reviewer if available; it is not independent human verification.",
            "- The randomization assumption, one-row-one-person assumption, measurement window, and external validity remain unverified.",
            "- The pooled p99 winsorization is degenerate and is not used as evidence.",
            "- Optional BCa bootstrap and extensive subgroup analyses were not run.",
        ]
        if len(uncertain):
            summary.extend(["", "## UNCERTAIN items", ""])
            summary.extend(
                f"- {r.claim_id}: {r.explanation}" for _, r in uncertain.iterrows()
            )
        (RESULTS_DIR / "claim_review_summary.md").write_text(
            "\n".join(summary) + "\n", encoding="utf-8"
        )
        log.log(review.to_string(index=False))
        log.log(f"PASS: {len(review)} claims reviewed; counts {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
