"""run_all.py — execute the full pipeline in order and write execution logs.

Outputs
-------
logs/raw_sha256.txt
logs/execution_log.txt
logs/run_log.md
"""
from __future__ import annotations

import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U

SCRIPTS = [
    "01_data_quality.py",
    "02_balance.py",
    "03_itt_main.py",
    "04_adjusted.py",
    "05_sensitivity.py",
    "06_secondary.py",
    "07_randomization.py",
    "08_power.py",
    "verify.py",
    "09_report.py",
]


def main() -> None:
    U.ensure_dirs()
    raw_hash = U.sha256(U.RAW_PATH)
    hash_file = U.LOG_DIR / "raw_sha256.txt"
    if hash_file.exists():
        recorded = hash_file.read_text().strip().split()[0]
        if recorded != raw_hash:
            raise SystemExit(
                f"Raw data changed since the first run: recorded {recorded}, now {raw_hash}"
            )
        print(f"[run_all] raw sha256 unchanged: {raw_hash}")
    else:
        hash_file.write_text(f"{raw_hash}  {U.RAW_PATH.name}\n")
        print(f"[run_all] recorded raw sha256={raw_hash}")

    log_lines = [
        f"# Execution log — {datetime.now(timezone.utc).isoformat()}",
        f"raw_sha256={raw_hash}",
        f"seed={U.SEED}; n_boot={U.N_BOOT}; n_perm={U.N_PERM}",
        "",
    ]
    timings = []
    for name in SCRIPTS:
        print(f"[run_all] running {name}")
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parent / name)],
            cwd=U.PROJECT,
            capture_output=True,
            text=True,
        )
        dt = time.perf_counter() - t0
        timings.append((name, dt, proc.returncode))
        header = f"===== {name} (exit={proc.returncode}, {dt:.1f}s) ====="
        print(header)
        print(proc.stdout)
        if proc.stderr.strip():
            print("STDERR:\n", proc.stderr)
        log_lines += [header, proc.stdout, proc.stderr, ""]
        if proc.returncode != 0:
            (U.LOG_DIR / "execution_log.txt").write_text("\n".join(log_lines))
            raise SystemExit(f"{name} failed with exit code {proc.returncode}")

    (U.LOG_DIR / "execution_log.txt").write_text("\n".join(log_lines))

    env = U.env_info()
    md = [
        "# Run log",
        "",
        f"- Date (UTC): {datetime.now(timezone.utc).isoformat()}",
        f"- Project: `{U.PROJECT}`",
        f"- Raw data: `{U.RAW_PATH}`",
        f"- Raw SHA-256: `{raw_hash}`",
        f"- Seed: {U.SEED}",
        f"- Bootstrap replicates: {U.N_BOOT} (spend CIs)",
        f"- Permutations: {U.N_PERM} (balance max-SMD, randomization inference)",
        "",
        "## Environment",
        "",
        "| Component | Version |",
        "|---|---|",
    ]
    for k, v in env.items():
        md.append(f"| {k} | {v} |")
    md += ["", "## Script timings", "", "| Script | Seconds | Exit |", "|---|---|---|"]
    for name, dt, rc in timings:
        md.append(f"| {name} | {dt:.1f} | {rc} |")
    md += [
        "",
        "## Command",
        "",
        "```",
        "python3 scripts/run_all.py",
        "```",
        "",
        "## Notes",
        "",
        "- No model (LLM) calls were used to compute any number; all estimates are from the scripts above.",
        "- The only stochastic components are the bootstrap and permutation tests, both seeded.",
        "- Full stdout/stderr: `logs/execution_log.txt`.",
    ]
    (U.LOG_DIR / "run_log.md").write_text("\n".join(md))
    print("[run_all] wrote logs/run_log.md and logs/execution_log.txt")


if __name__ == "__main__":
    main()
