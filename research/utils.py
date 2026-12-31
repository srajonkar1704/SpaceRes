"""Shared utilities for SpaceRes Stage 2+ research scripts."""

from __future__ import annotations

import hashlib
import importlib.metadata as importlib_metadata
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent

KEY_PACKAGES = [
    "numpy",
    "pandas",
    "scipy",
    "scikit-learn",
    "xgboost",
    "joblib",
    "PyYAML",
    "pytest",
]


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def get_git_info() -> dict[str, str]:
    """Return current git branch, commit SHA, and dirty flag."""
    def _run(args: list[str]) -> str:
        return subprocess.check_output(args, cwd=BASE_DIR, text=True).strip()

    return {
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "commit_short": _run(["git", "rev-parse", "--short", "HEAD"]),
        "dirty": str(bool(_run(["git", "status", "--porcelain"]))),
    }


def get_package_versions() -> dict[str, str]:
    """Return installed versions of key Python packages."""
    installed: dict[str, str] = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            installed[name.lower()] = dist.version
    return {
        "python": platform.python_version(),
        "executable": sys.executable,
        "packages": {pkg: installed.get(pkg.lower(), "NOT INSTALLED") for pkg in KEY_PACKAGES},
    }


def write_run_manifest(
    out_dir: Path,
    *,
    run_id: str,
    task_id: str,
    command: str,
    config: dict[str, Any],
    seeds: list[int] | dict[str, Any],
    input_paths: list[Path],
    extra: dict[str, Any] | None = None,
) -> Path:
    """Write standardized run provenance manifest to `out_dir/run_metadata.json`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    checksums = {
        p.relative_to(BASE_DIR).as_posix() if p.is_relative_to(BASE_DIR) else str(p): sha256_file(p)
        for p in input_paths
        if p.exists()
    }
    payload: dict[str, Any] = {
        "run_id": run_id,
        "task_id": task_id,
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "command": command,
        "git": get_git_info(),
        "environment": get_package_versions(),
        "inputs_sha256": checksums,
        "seeds": seeds,
        "config": config,
    }
    if extra:
        payload.update(extra)
    manifest_path = out_dir / "run_metadata.json"
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return manifest_path
