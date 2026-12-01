"""Stage 10: run the full completion gate and record its outcome."""

from __future__ import annotations

import json
import os
import subprocess
import sys

from common import PROJECT_ROOT, RESULTS_DIR, StageLogger, dump_json, get_run_id, utc_now


def main() -> int:
    run_id = get_run_id()
    with StageLogger("10_final_gate", run_id) as log:
        log.log(f"=== Stage 10 final gate | run {run_id} | {utc_now()} ===")
        env = dict(os.environ)
        env["RUN_ID"] = run_id
        proc = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "checks" / "run_all_checks.py"), "--mode", "full"],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        log.log(proc.stdout)
        if proc.stderr:
            log.log("STDERR:")
            log.log(proc.stderr)
        try:
            outcome = json.loads(proc.stdout)
        except json.JSONDecodeError:
            outcome = {"raw_stdout": proc.stdout, "exit_code": proc.returncode}
        outcome["exit_code"] = proc.returncode
        outcome["run_id"] = run_id
        dump_json(outcome, "final_gate.json")
        log.log(f"exit code: {proc.returncode}")
        if proc.returncode != 0:
            log.log("FAIL: final verification gate did not pass")
            return proc.returncode
        log.log("PASS: final verification gate passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
