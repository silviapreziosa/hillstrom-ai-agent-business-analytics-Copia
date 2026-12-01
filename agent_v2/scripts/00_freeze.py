"""Stage 00: freeze inputs, plan, environment, and seeds."""

from __future__ import annotations

import shutil
import sys

from common import (
    CONFIG_PATH,
    LOGS_DIR,
    PROJECT_ROOT,
    RAW_PATH,
    StageLogger,
    dump_json,
    environment_snapshot,
    get_run_id,
    load_config,
    sha256_file,
    utc_now,
)


def main() -> int:
    run_id = get_run_id()
    cfg = load_config()
    with StageLogger("00_freeze", run_id) as log:
        log.log(f"=== Stage 00 freeze | run {run_id} | {utc_now()} ===")

        raw_hash = sha256_file(RAW_PATH)
        expected = cfg["dataset"].get("sha256")
        log.log(f"raw path: {RAW_PATH}")
        log.log(f"raw sha256: {raw_hash}")
        log.log(f"expected sha256: {expected}")
        if expected and raw_hash != expected:
            log.log("FAIL: raw input hash does not match the frozen configuration")
            return 2

        plan_path = PROJECT_ROOT / "plan.md"
        if not plan_path.exists():
            log.log("FAIL: plan.md is missing")
            return 2
        plan_hash = sha256_file(plan_path)
        frozen_dir = LOGS_DIR / f"run_{run_id}"
        frozen_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(plan_path, frozen_dir / "plan_frozen.md")
        shutil.copyfile(CONFIG_PATH, frozen_dir / "analysis_config_frozen.yaml")
        (frozen_dir / "plan_hash.txt").write_text(plan_hash + "\n", encoding="utf-8")
        (frozen_dir / "input_sha256.txt").write_text(raw_hash + "\n", encoding="utf-8")
        log.log(f"plan sha256: {plan_hash}")

        env = environment_snapshot()
        dump_json(env, "environment.json", frozen_dir)
        dump_json(
            {
                "seed": cfg["seed"],
                "permutations": cfg["permutations"],
                "note": "All stochastic procedures use numpy.random.default_rng(seed).",
            },
            "seeds.json",
            frozen_dir,
        )
        dump_json(
            {
                "run_id": run_id,
                "started_utc": utc_now(),
                "raw_sha256": raw_hash,
                "plan_sha256": plan_hash,
                "config_sha256": sha256_file(CONFIG_PATH),
                "stage": "00_freeze",
                "status": "ok",
            },
            "run_manifest.json",
            frozen_dir,
        )
        log.log("PASS: inputs frozen and hashes recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
