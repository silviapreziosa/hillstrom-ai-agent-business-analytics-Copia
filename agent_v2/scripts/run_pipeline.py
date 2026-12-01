"""Orchestrate the analysis pipeline with a unique run ID and fail-fast behavior."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from common import LOGS_DIR, PROJECT_ROOT, load_config, sha256_file, utc_now

STAGES = [
    "00_freeze.py",
    "01_audit.py",
    "02_descriptives.py",
    "03_primary.py",
    "04_decomposition.py",
    "05_sensitivity.py",
    "06_traceability.py",
    "07_verify.py",
    "08_build_report.py",
    "09_claim_review.py",
    "10_final_gate.py",
    "11_finalize_review.py",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_run"
    log_dir = LOGS_DIR / f"run_{run_id}"
    log_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = log_dir / "pipeline_manifest.json"
    manifest = {
        "run_id": run_id,
        "started_utc": utc_now(),
        "stages": [],
        "status": "running",
    }

    env = dict(os.environ)
    env["RUN_ID"] = run_id

    for stage in STAGES:
        stage_path = PROJECT_ROOT / "scripts" / stage
        started = utc_now()
        proc = subprocess.run(
            [sys.executable, str(stage_path)],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        record = {
            "stage": stage,
            "started_utc": started,
            "finished_utc": utc_now(),
            "exit_code": proc.returncode,
            "stdout_chars": len(proc.stdout),
            "stderr_chars": len(proc.stderr),
        }
        manifest["stages"].append(record)
        # Stage-specific loggers already append; keep a pipeline-level copy.
        with open(log_dir / f"pipeline_{stage}.log", "w", encoding="utf-8") as fh:
            fh.write(proc.stdout)
            if proc.stderr:
                fh.write("\nSTDERR\n")
                fh.write(proc.stderr)
        print(f"[{stage}] exit={proc.returncode}")
        if proc.returncode != 0:
            manifest["status"] = "failed"
            manifest["failed_stage"] = stage
            manifest["failure_stdout"] = proc.stdout[-4000:]
            manifest["failure_stderr"] = proc.stderr[-4000:]
            manifest["finished_utc"] = utc_now()
            with open(manifest_path, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh, indent=2)
            print(f"FAIL: stage {stage} exited {proc.returncode}")
            if proc.stderr:
                print(proc.stderr[-4000:])
            return proc.returncode

    manifest["status"] = "complete"
    manifest["finished_utc"] = utc_now()
    manifest["raw_sha256"] = sha256_file(PROJECT_ROOT / "data" / "raw" / "hillstorm_no_indices.csv")
    gate_path = PROJECT_ROOT / "results" / "final_gate.json"
    if gate_path.exists():
        with open(gate_path, encoding="utf-8") as fh:
            manifest["final_gate"] = json.load(fh)
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"Pipeline completed. Run ID: {run_id}")
    if manifest.get("final_gate", {}).get("final_gate") is True:
        print("Final verification gate: PASS")
    else:
        print("Final verification gate: NOT PASSED — inspect results/final_gate.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
