"""Shared utilities for the Hillstrom ITT analysis pipeline."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config" / "analysis.yaml"
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RESULTS_DIR = PROJECT_ROOT / "results"
LOGS_DIR = PROJECT_ROOT / "logs"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_run_id() -> str:
    run_id = os.environ.get("RUN_ID")
    if run_id:
        return run_id
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}_adhoc"


def run_log_dir(run_id: str | None = None) -> Path:
    rid = run_id or get_run_id()
    path = LOGS_DIR / f"run_{rid}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_raw_pandas() -> pd.DataFrame:
    return pd.read_csv(RAW_PATH)


def write_csv(df: pd.DataFrame, name: str) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / name
    df.to_csv(path, index=False)
    return path


def read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS_DIR / name)


def dump_json(obj, name: str, directory: Path | None = None) -> Path:
    target_dir = directory or RESULTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / name
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, default=str)
    return path


def environment_snapshot() -> dict:
    return {
        "timestamp_utc": utc_now(),
        "python": sys.version,
        "platform": platform.platform(),
        "executable": sys.executable,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "cwd": str(Path.cwd()),
        "project_root": str(PROJECT_ROOT),
    }


class StageLogger:
    """Write stage output to both stdout and an append-only log file."""

    def __init__(self, stage: str, run_id: str | None = None):
        self.stage = stage
        self.run_id = run_id or get_run_id()
        log_dir = run_log_dir(self.run_id)
        self.path = log_dir / f"{stage}.log"
        self._fh = open(self.path, "a", encoding="utf-8")

    def log(self, message: str = "") -> None:
        print(message)
        self._fh.write(message + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc is not None:
            import traceback

            self._fh.write("\nEXCEPTION\n")
            self._fh.write("".join(traceback.format_exception(exc_type, exc, tb)))
            self._fh.flush()
        self.close()
        return False


def slug(text: str) -> str:
    return (
        text.lower()
        .replace("'", "")
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
    )


def arm_slug(arm: str) -> str:
    return {
        "Mens E-Mail": "mens",
        "Womens E-Mail": "womens",
        "No E-Mail": "no_email",
    }.get(arm, slug(arm))
