"""S1-1: Read-only inventory, SHA-256 checksums, and environment audit.

Writes outputs exclusively to results/runs/s1_1_inventory/.
Does not modify any existing data, results, models, or notebooks.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.metadata as importlib_metadata
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_1_inventory"

DATASET_PATHS = [
    "data/raw/PHL-EC.csv",
    "ResDA/NASA_exoplanet_dataset.csv",
    "data/processed/tsm_validated_candidates.csv",
    "data/processed/tsm_nasa_validation.csv",
    "data/processed/exoplanet_model_dataset.csv",
    "data/processed/matched_data.csv",
]

ARTIFACT_DIRS = [
    "notebook/saved_models",
    "notebook/calibration",
    "results/active_learning",
    "results/final_evaluation",
    "results/final_figures",
    "results/metrics",
    "results/predictions",
    "reports",
]

KEY_PYTHON_PACKAGES = [
    "numpy",
    "pandas",
    "scipy",
    "scikit-learn",
    "imbalanced-learn",
    "joblib",
    "matplotlib",
    "seaborn",
    "PyYAML",
    "pytest",
    "tqdm",
    "astropy",
    "astroquery",
    "uncertainties",
    "jupyter",
    "xgboost",
]

KEY_R_PACKAGES = [
    "renv",
    "tidyverse",
    "dplyr",
    "tidyr",
    "readr",
    "ggplot2",
    "janitor",
    "skimr",
    "naniar",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_git_info() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        return subprocess.check_output(args, cwd=BASE_DIR, text=True).strip()

    return {
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "commit_short": _run(["git", "rev-parse", "--short", "HEAD"]),
        "dirty": str(bool(_run(["git", "status", "--porcelain"]))),
    }


def file_record(rel_path: str) -> dict[str, Any]:
    full_path = BASE_DIR / rel_path
    stat = full_path.stat()
    return {
        "path": rel_path,
        "bytes": stat.st_size,
        "mtime_utc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
        "sha256": sha256_file(full_path),
    }


def summarize_dataset(rel_path: str) -> dict[str, Any]:
    full_path = BASE_DIR / rel_path
    df = pd.read_csv(full_path, low_memory=False)
    # Strip trailing unnamed empty column artifact only for inspection reporting
    unnamed_cols = [c for c in df.columns if c.startswith("Unnamed:")]

    target_col = None
    for candidate in ("P. Habitable", "p_habitable"):
        if candidate in df.columns:
            target_col = candidate
            break

    label_counts: dict[str, int] = {}
    if target_col is not None:
        vc = df[target_col].value_counts(dropna=False).sort_index()
        label_counts = {str(k): int(v) for k, v in vc.items()}

    host_col = None
    for candidate in ("S. Name", "hostname"):
        if candidate in df.columns:
            host_col = candidate
            break

    unique_hosts = int(df[host_col].nunique(dropna=True)) if host_col else None
    positive_hosts = None
    if host_col and target_col:
        pos_mask = pd.to_numeric(df[target_col], errors="coerce") == 1
        positive_hosts = int(df.loc[pos_mask, host_col].nunique(dropna=True))

    name_col = None
    for candidate in ("P. Name", "pl_name"):
        if candidate in df.columns:
            name_col = candidate
            break
    unique_planets = int(df[name_col].nunique(dropna=True)) if name_col else None

    return {
        "path": rel_path,
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "unnamed_columns": ";".join(unnamed_cols) if unnamed_cols else "",
        "target_col": target_col or "",
        "label_counts": json.dumps(label_counts, sort_keys=True),
        "planet_name_col": name_col or "",
        "unique_planets": unique_planets if unique_planets is not None else "",
        "host_col": host_col or "",
        "unique_hosts": unique_hosts if unique_hosts is not None else "",
        "positive_hosts": positive_hosts if positive_hosts is not None else "",
        "sha256": sha256_file(full_path),
    }


def collect_python_env() -> dict[str, Any]:
    installed: dict[str, str] = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            installed[name] = dist.version

    key_versions: dict[str, str] = {}
    lower_map = {k.lower(): v for k, v in installed.items()}
    for pkg in KEY_PYTHON_PACKAGES:
        key_versions[pkg] = lower_map.get(pkg.lower(), "NOT INSTALLED")

    return {
        "executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "installed_package_count": len(installed),
        "key_packages": key_versions,
    }


def collect_r_env() -> dict[str, Any]:
    lock_path = BASE_DIR / "ResDA" / "renv.lock"
    with lock_path.open("r", encoding="utf-8") as fh:
        lock_data = json.load(fh)

    packages = lock_data.get("Packages", {})
    key_versions = {
        pkg: packages[pkg]["Version"] if pkg in packages else "NOT IN LOCKFILE"
        for pkg in KEY_R_PACKAGES
    }
    return {
        "lockfile": "ResDA/renv.lock",
        "lockfile_sha256": sha256_file(lock_path),
        "r_version": lock_data.get("R", {}).get("Version", "UNKNOWN"),
        "repositories": lock_data.get("R", {}).get("Repositories", []),
        "locked_package_count": len(packages),
        "key_packages": key_versions,
    }


def write_proposed_requirements(py_env: dict[str, Any], out_path: Path) -> None:
    kp = py_env["key_packages"]
    lines = [
        "# Proposed minimal pinned requirements for SpaceRes research/ (Stage 1 draft)",
        f"# Audited on Python {py_env['python_version']} (.sr environment)",
        "# Status: PROPOSAL ONLY — do not install or overwrite requirements.txt without approval.",
        "",
        "# Core data & scientific computing",
        f"numpy=={kp['numpy']}",
        f"pandas=={kp['pandas']}",
        f"scipy=={kp['scipy']}",
        "",
        "# Modelling & persistence",
        f"scikit-learn=={kp['scikit-learn']}",
        f"joblib=={kp['joblib']}",
        "",
        "# Plotting & config",
        f"matplotlib=={kp['matplotlib']}",
        f"seaborn=={kp['seaborn']}",
        f"PyYAML=={kp['PyYAML']}",
        "",
        "# Testing",
        f"pytest=={kp['pytest']}",
        "",
        "# Optional (already installed in .sr; include only if used in frozen METHODOLOGY.md)",
        f"# imbalanced-learn=={kp['imbalanced-learn']}",
        f"# tqdm=={kp['tqdm']}",
        f"# astropy=={kp['astropy']}",
        "",
        "# Pending approval (NOT installed in .sr; required only if approved for Stage 2)",
        "# xgboost==<version-to-pin-on-approval>",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now(tz=timezone.utc).isoformat()
        line = f"[{stamp}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-1 inventory, checksums, and environment audit.")
    git_info = get_git_info()
    log(f"Git: branch={git_info['branch']} commit={git_info['commit_short']} dirty={git_info['dirty']}")

    # 1. File manifest
    all_paths: list[str] = list(DATASET_PATHS) + ["ResDA/renv.lock", "requirements.txt"]
    for rel_dir in ARTIFACT_DIRS:
        dir_path = BASE_DIR / rel_dir
        if dir_path.exists():
            for p in sorted(dir_path.rglob("*")):
                if p.is_file():
                    all_paths.append(p.relative_to(BASE_DIR).as_posix())

    # Preserve order, drop duplicates
    seen: set[str] = set()
    unique_paths = [p for p in all_paths if not (p in seen or seen.add(p))]

    manifest_rows = [file_record(p) for p in unique_paths]
    manifest_csv = OUT_DIR / "file_manifest.csv"
    with manifest_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["path", "bytes", "mtime_utc", "sha256"])
        writer.writeheader()
        writer.writerows(manifest_rows)
    log(f"Wrote {len(manifest_rows)} entries to {manifest_csv.relative_to(BASE_DIR)}")

    # 2. Dataset summaries
    dataset_rows = [summarize_dataset(p) for p in DATASET_PATHS]
    dataset_csv = OUT_DIR / "dataset_summary.csv"
    fieldnames = [
        "path",
        "rows",
        "columns",
        "unnamed_columns",
        "target_col",
        "label_counts",
        "planet_name_col",
        "unique_planets",
        "host_col",
        "unique_hosts",
        "positive_hosts",
        "sha256",
    ]
    with dataset_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(dataset_rows)
    log(f"Wrote {len(dataset_rows)} dataset summaries to {dataset_csv.relative_to(BASE_DIR)}")

    # 3. Environment summary
    py_env = collect_python_env()
    r_env = collect_r_env()
    env_payload = {"python": py_env, "r": r_env}
    env_json = OUT_DIR / "environment.json"
    env_json.write_text(json.dumps(env_payload, indent=2) + "\n", encoding="utf-8")
    log(
        f"Python {py_env['python_version']} ({py_env['installed_package_count']} pkgs); "
        f"R {r_env['r_version']} ({r_env['locked_package_count']} locked pkgs)."
    )

    # 4. Proposed minimal research requirements
    req_draft = OUT_DIR / "proposed_research_requirements.txt"
    write_proposed_requirements(py_env, req_draft)
    log(f"Wrote proposed minimal requirements to {req_draft.relative_to(BASE_DIR)}")

    # 5. Markdown report
    report_lines = [
        "# S1-1 Inventory, Checksums, and Environment Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Git branch / commit:** `{git_info['branch']}` @ `{git_info['commit']}` (dirty={git_info['dirty']})",
        "- **Command:** `.sr/bin/python research/audit/s1_1_inventory.py`",
        "",
        "## Datasets",
        "",
        "| Path | Rows | Cols | Target | Label counts | Unique planets | Unique hosts | Pos hosts | SHA-256 (prefix) |",
        "|---|---:|---:|---|---|---:|---:|---:|---|",
    ]
    for r in dataset_rows:
        report_lines.append(
            f"| `{r['path']}` | {r['rows']} | {r['columns']} | `{r['target_col']}` | `{r['label_counts']}` | "
            f"{r['unique_planets']} | {r['unique_hosts']} | {r['positive_hosts']} | `{r['sha256'][:12]}` |"
        )
    unnamed_notes = [f"`{r['path']}` (`{r['unnamed_columns']}`)" for r in dataset_rows if r["unnamed_columns"]]
    if unnamed_notes:
        report_lines.extend(["", f"- **Unnamed trailing columns detected:** {', '.join(unnamed_notes)} (e.g., trailing comma in header)."])

    report_lines.extend([
        "",
        "## Python Environment (`.sr`)",
        "",
        f"- **Python version:** `{py_env['python_version']}`",
        f"- **Platform:** `{py_env['platform']}`",
        f"- **Installed packages:** {py_env['installed_package_count']}",
        "",
        "| Package | Version |",
        "|---|---|",
    ])
    for pkg, ver in py_env["key_packages"].items():
        report_lines.append(f"| `{pkg}` | `{ver}` |")

    report_lines.extend([
        "",
        "## R Environment (`ResDA/renv.lock`)",
        "",
        f"- **R version:** `{r_env['r_version']}`",
        f"- **Locked packages:** {r_env['locked_package_count']}",
        f"- **Lockfile SHA-256:** `{r_env['lockfile_sha256']}`",
        "",
        "| Package | Version |",
        "|---|---|",
    ])
    for pkg, ver in r_env["key_packages"].items():
        report_lines.append(f"| `{pkg}` | `{ver}` |")

    report_lines.extend([
        "",
        "## Artifacts Indexed",
        "",
        f"- Total files hashed in `file_manifest.csv`: **{len(manifest_rows)}**",
        "- Proposed minimal research requirements draft: `proposed_research_requirements.txt` (not installed).",
        "- **Note on `xgboost`:** Not installed in `.sr`; requires explicit user approval before Stage 2 installation.",
        "",
    ])

    report_md = OUT_DIR / "inventory_report.md"
    report_md.write_text("\n".join(report_lines), encoding="utf-8")

    # 6. Run metadata
    metadata = {
        "run_id": "s1_1_inventory",
        "task_id": "S1-1",
        "command": ".sr/bin/python research/audit/s1_1_inventory.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info,
        "python_version": py_env["python_version"],
        "outputs": [
            "file_manifest.csv",
            "dataset_summary.csv",
            "environment.json",
            "proposed_research_requirements.txt",
            "inventory_report.md",
            "run.log",
        ],
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-1 audit complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
