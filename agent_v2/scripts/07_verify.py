"""Stage 07: preliminary verification of analysis outputs (report checks pending)."""

from __future__ import annotations

import os
import subprocess
import sys

from common import PROJECT_ROOT, StageLogger, get_run_id, utc_now


def main() -> int:
    run_id = get_run_id()
    with StageLogger("07_verify", run_id) as log:
        log.log(f"=== Stage 07 preliminary verification | run {run_id} | {utc_now()} ===")
        env = dict(os.environ)
        env["RUN_ID"] = run_id
        proc = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "checks" / "run_all_checks.py"), "--mode", "analysis"],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        log.log(proc.stdout)
        if proc.stderr:
            log.log("STDERR:")
            log.log(proc.stderr)
        log.log(f"exit code: {proc.returncode}")
        if proc.returncode != 0:
            log.log("FAIL: preliminary verification returned nonzero")
            return proc.returncode
        log.log("PASS: preliminary analysis checks passed; report and claim checks remain PENDING")
    return 0


if __name__ == "__main__":
    sys.exit(main())
