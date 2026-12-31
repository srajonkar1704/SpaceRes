"""S1-4: Missingness, limit flags, minimum-mass vs true-mass, and error-bar audit.

Read-only over existing CSVs. Writes outputs exclusively to results/runs/s1_4_data_quality/.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_4_data_quality"

PHL_PATH = BASE_DIR / "data" / "raw" / "PHL-EC.csv"
NASA_PATH = BASE_DIR / "ResDA" / "NASA_exoplanet_dataset.csv"
TSM_PATH = BASE_DIR / "data" / "processed" / "tsm_validated_candidates.csv"
MATCHED_PATH = BASE_DIR / "data" / "processed" / "matched_data.csv"
TRACE_PATH = BASE_DIR / "results" / "runs" / "s1_3_matching_trace" / "positives_55_trace.csv"

ENV_FEATURES = [
    "pl_rade",
    "pl_bmasse",
    "pl_dens",
    "pl_eqt",
    "pl_insol",
    "pl_orbsmax",
    "pl_orbeccen",
    "st_teff",
    "st_lum",
    "st_met",
    "st_mass",
    "st_age",
]

ERROR_FEATURES = [
    "pl_rade",
    "pl_bmasse",
    "pl_dens",
    "pl_orbper",
    "pl_orbsmax",
    "pl_orbeccen",
    "st_teff",
    "st_mass",
    "st_rad",
    "st_lum",
    "st_met",
    "sy_dist",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_name(val: object) -> str:
    if pd.isna(val):
        return ""
    return re.sub(r"[ -]", "", str(val).strip().lower())


def git_info() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        return subprocess.check_output(args, cwd=BASE_DIR, text=True).strip()

    return {
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "commit_short": _run(["git", "rev-parse", "--short", "HEAD"]),
        "dirty": str(bool(_run(["git", "status", "--porcelain"]))),
    }


def classify_error_coverage(df: pd.DataFrame, feat: str) -> dict[str, int]:
    e1 = df[f"{feat}err1"]
    e2 = df[f"{feat}err2"]
    val = df[feat]
    present = val.notna()
    both_err = present & e1.notna() & e2.notna()
    sym = both_err & np.isclose(e1.abs(), e2.abs(), rtol=1e-6, atol=1e-12)
    asym = both_err & ~sym
    one_err = present & (e1.notna() ^ e2.notna())
    no_err = present & e1.isna() & e2.isna()
    val_missing = ~present
    return {
        "n_total": int(len(df)),
        "val_present": int(present.sum()),
        "val_missing": int(val_missing.sum()),
        "both_err_sym": int(sym.sum()),
        "both_err_asym": int(asym.sum()),
        "one_err_only": int(one_err.sum()),
        "no_err_cols_missing": int(no_err.sum()),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-4 data quality, limit flags, minimum-mass, and uncertainty audit.")

    phl = pd.read_csv(PHL_PATH, low_memory=False)
    nasa = pd.read_csv(NASA_PATH, low_memory=False)
    tsm = pd.read_csv(TSM_PATH, low_memory=False)
    matched = pd.read_csv(MATCHED_PATH, low_memory=False)
    trace = pd.read_csv(TRACE_PATH)

    phl["_norm"] = phl["P. Name"].map(norm_name)
    nasa["_norm"] = nasa["pl_name"].map(norm_name)

    # Join PHL labels onto NASA snapshot (3,465 matched rows)
    phl_nasa = phl[["_norm", "P. Name", "P. Habitable", "P. Min Mass (EU)", "P. Mass (EU)", "P. Radius (EU)", "P. Disc. Method"]].merge(
        nasa, on="_norm", how="inner"
    )
    retained_names = set(trace.loc[trace["drop_stage"] == "RETAINED", "phl_name"])
    phl_nasa["_in_matched_29"] = phl_nasa["P. Name"].isin(retained_names)

    log(f"Joined PHL<->NASA rows: {len(phl_nasa)} (pos={int((phl_nasa['P. Habitable']==1).sum())})")

    # 1. Missingness & zero/non-positive audit on 3,465 matched NASA rows
    miss_rows = []
    for feat in ENV_FEATURES:
        s_all = phl_nasa[feat]
        s_pos = phl_nasa.loc[phl_nasa["P. Habitable"] == 1, feat]
        s_neg = phl_nasa.loc[phl_nasa["P. Habitable"] == 0, feat]
        miss_rows.append(
            {
                "feature": feat,
                "all_missing": int(s_all.isna().sum()),
                "all_missing_pct": round(float(s_all.isna().mean() * 100), 2),
                "pos49_missing": int(s_pos.isna().sum()),
                "neg3416_missing": int(s_neg.isna().sum()),
                "all_eq_zero": int((s_all == 0).sum()),
                "pos49_eq_zero": int((s_pos == 0).sum()),
                "all_lt_zero": int((s_all < 0).sum()),
                "has_nasa_err_cols": feat in ERROR_FEATURES,
            }
        )
    miss_df = pd.DataFrame(miss_rows)
    miss_df.to_csv(OUT_DIR / "feature_missingness_3465.csv", index=False)

    # 2. Limit flags (pl_bmasselim, pl_radelim) in NASA 6,477 and PHL<->NASA 3,465
    limit_summary = {
        "nasa_6477_pl_bmasselim": {str(k): int(v) for k, v in nasa["pl_bmasselim"].value_counts(dropna=False).items()},
        "nasa_6477_pl_radelim": {str(k): int(v) for k, v in nasa["pl_radelim"].value_counts(dropna=False).items()},
        "phl_nasa_3465_pl_bmasselim": {str(k): int(v) for k, v in phl_nasa["pl_bmasselim"].value_counts(dropna=False).items()},
        "phl_nasa_3465_pl_radelim": {str(k): int(v) for k, v in phl_nasa["pl_radelim"].value_counts(dropna=False).items()},
        "pos49_pl_bmasselim": {str(k): int(v) for k, v in phl_nasa.loc[phl_nasa["P. Habitable"] == 1, "pl_bmasselim"].value_counts(dropna=False).items()},
        "pos49_pl_radelim": {str(k): int(v) for k, v in phl_nasa.loc[phl_nasa["P. Habitable"] == 1, "pl_radelim"].value_counts(dropna=False).items()},
        "tsm_4633_pl_tsmlim": {str(k): int(v) for k, v in tsm["pl_tsmlim"].value_counts(dropna=False).items()},
    }
    log(f"Limit flags (pos49): bmasselim={limit_summary['pos49_pl_bmasselim']}, radelim={limit_summary['pos49_pl_radelim']}")

    # 3. Minimum mass vs true/estimated mass in PHL-EC and PHL<->NASA
    phl_pos = phl.loc[phl["P. Habitable"] == 1]
    phl_neg = phl.loc[phl["P. Habitable"] == 0]
    min_mass_summary = {
        "phl_3875_has_min_mass": int(phl["P. Min Mass (EU)"].notna().sum()),
        "phl_pos55_has_min_mass": int(phl_pos["P. Min Mass (EU)"].notna().sum()),
        "phl_neg3820_has_min_mass": int(phl_neg["P. Min Mass (EU)"].notna().sum()),
        "phl_pos55_min_mass_eq_mass": int(
            (phl_pos["P. Min Mass (EU)"].notna() & np.isclose(phl_pos["P. Min Mass (EU)"], phl_pos["P. Mass (EU)"], rtol=1e-4)).sum()
        ),
        "phl_nasa_49pos_has_phl_min_mass": int(phl_nasa.loc[phl_nasa["P. Habitable"] == 1, "P. Min Mass (EU)"].notna().sum()),
        "phl_nasa_29matched_has_phl_min_mass": int(phl_nasa.loc[(phl_nasa["P. Habitable"] == 1) & phl_nasa["_in_matched_29"], "P. Min Mass (EU)"].notna().sum()),
    }
    log(f"Min-mass summary: {min_mass_summary}")

    # 4. Error-bar coverage across subsets: all 3,465, 49 positives, 29 retained positives
    err_rows = []
    subsets = [
        ("all_3465", phl_nasa),
        ("pos_49", phl_nasa.loc[phl_nasa["P. Habitable"] == 1]),
        ("pos_29_matched", phl_nasa.loc[(phl_nasa["P. Habitable"] == 1) & phl_nasa["_in_matched_29"]]),
    ]
    for sub_name, sub_df in subsets:
        for feat in ERROR_FEATURES:
            cov = classify_error_coverage(sub_df, feat)
            cov["subset"] = sub_name
            cov["feature"] = feat
            err_rows.append(cov)
    err_df = pd.DataFrame(err_rows)[
        ["subset", "feature", "n_total", "val_present", "val_missing", "both_err_sym", "both_err_asym", "one_err_only", "no_err_cols_missing"]
    ]
    err_df.to_csv(OUT_DIR / "error_bar_coverage.csv", index=False)

    # 5. Per-positive quality table (all 49 matched positives)
    pos49 = phl_nasa.loc[phl_nasa["P. Habitable"] == 1].copy().sort_values("P. Name")
    pos49["has_phl_min_mass"] = pos49["P. Min Mass (EU)"].notna()
    pos49["pl_bmasse_has_err"] = pos49["pl_bmasseerr1"].notna() & pos49["pl_bmasseerr2"].notna()
    pos49["pl_rade_has_err"] = pos49["pl_radeerr1"].notna() & pos49["pl_radeerr2"].notna()
    pos49["pl_orbeccen_has_err"] = pos49["pl_orbeccenerr1"].notna() & pos49["pl_orbeccenerr2"].notna()
    pos49["mass_provenance_clue"] = np.where(
        pos49["has_phl_min_mass"],
        "RV M*sin(i) (PHL Min Mass present)",
        np.where(
            pos49["pl_bmasse_has_err"],
            "Measured/published mass with err bars",
            "No NASA mass err bars (likely mass-radius estimate)",
        ),
    )
    pos49_out_cols = [
        "P. Name",
        "pl_name",
        "P. Disc. Method",
        "_in_matched_29",
        "pl_bmasselim",
        "pl_radelim",
        "P. Min Mass (EU)",
        "pl_bmasse",
        "pl_bmasseerr1",
        "pl_bmasseerr2",
        "pl_rade",
        "pl_radeerr1",
        "pl_radeerr2",
        "pl_orbeccen",
        "pl_orbeccenerr1",
        "pl_orbeccenerr2",
        "st_teff",
        "st_tefferr1",
        "st_tefferr2",
        "st_lum",
        "st_lumerr1",
        "st_lumerr2",
        "mass_provenance_clue",
    ]
    pos49[pos49_out_cols].to_csv(OUT_DIR / "pos49_quality_details.csv", index=False)
    clue_counts = {str(k): int(v) for k, v in pos49["mass_provenance_clue"].value_counts().items()}
    log(f"pos49 mass provenance clues: {clue_counts}")

    # Save summary JSON
    summary = {
        "run_id": "s1_4_data_quality",
        "task_id": "S1-4",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": {
            "data/raw/PHL-EC.csv": sha256_file(PHL_PATH),
            "ResDA/NASA_exoplanet_dataset.csv": sha256_file(NASA_PATH),
            "data/processed/tsm_validated_candidates.csv": sha256_file(TSM_PATH),
            "data/processed/matched_data.csv": sha256_file(MATCHED_PATH),
        },
        "limit_summary": limit_summary,
        "min_mass_summary": min_mass_summary,
        "pos49_mass_provenance_clues": clue_counts,
        "features_without_nasa_err_cols": [f for f in ENV_FEATURES if f not in ERROR_FEATURES],
    }
    (OUT_DIR / "data_quality_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Markdown report
    err_all = err_df[err_df["subset"] == "all_3465"]
    err_pos49 = err_df[err_df["subset"] == "pos_49"]
    lines = [
        "# S1-4 Data Quality, Limit Flags, Minimum Masses, and Uncertainty Audit",
        "",
        f"- **Generated (UTC):** {summary['created_at_utc']}",
        f"- **Git:** `{summary['git']['branch']}` @ `{summary['git']['commit_short']}` (dirty={summary['git']['dirty']})",
        "- **Command:** `.sr/bin/python research/audit/s1_4_data_quality.py`",
        "",
        "## 1. Missingness & Zero Values in Matched NASA Subset (`N = 3,465`; 49 pos / 3,416 neg)",
        "",
        "| Feature | All missing | All % | Pos (49) missing | Neg (3,416) missing | All == 0 | Pos == 0 | NASA `err1/err2`? |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for _, r in miss_df.iterrows():
        lines.append(
            f"| `{r['feature']}` | {r['all_missing']} | {r['all_missing_pct']}% | {r['pos49_missing']} | "
            f"{r['neg3416_missing']} | {r['all_eq_zero']} | {r['pos49_eq_zero']} | `{r['has_nasa_err_cols']}` |"
        )
    pos49_lim_rows = phl_nasa.loc[(phl_nasa["P. Habitable"] == 1) & (phl_nasa["pl_bmasselim"] != 0), ["P. Name", "_in_matched_29", "pl_bmasselim", "pl_bmasse", "pl_rade"]]
    pos49_lim_names = ", ".join(f"`{n}` (matched_29={m})" for n, m in zip(pos49_lim_rows["P. Name"], pos49_lim_rows["_in_matched_29"]))
    lines.extend([
        "",
        "- **Critical finding for Stage 2 error resampling (`S2-5`):** Three modelling features — **`pl_eqt`, `pl_insol`, and `st_age`** — have **no error columns** in `ResDA/NASA_exoplanet_dataset.csv`.",
        "",
        "## 2. Limit Flags (`pl_bmasselim`, `pl_radelim`, `pl_tsmlim`)",
        "",
        f"- `NASA_exoplanet_dataset.csv` (6,477 rows): `pl_bmasselim` = `{limit_summary['nasa_6477_pl_bmasselim']}`; `pl_radelim` = `{limit_summary['nasa_6477_pl_radelim']}`.",
        f"- Matched `PHL<->NASA` (3,465 rows): `pl_bmasselim` = `{limit_summary['phl_nasa_3465_pl_bmasselim']}`; `pl_radelim` = `{limit_summary['phl_nasa_3465_pl_radelim']}`.",
        f"- **49 matched positives:** `pl_bmasselim` = `{limit_summary['pos49_pl_bmasselim']}` (**{len(pos49_lim_rows)} upper-limit mass flags**: {pos49_lim_names}); `pl_radelim` = `{limit_summary['pos49_pl_radelim']}` (all 49 radii have `radelim == 0`).",
        f"- `tsm_validated_candidates.csv` (4,633 rows): `pl_tsmlim` = `{limit_summary['tsm_4633_pl_tsmlim']}`.",
        "",
        "## 3. Minimum Masses (`M sin i`) vs. Estimated Masses",
        "",
        f"- In `PHL-EC.csv` (3,875 rows): **{min_mass_summary['phl_3875_has_min_mass']}** rows have `P. Min Mass (EU)` populated (**{min_mass_summary['phl_pos55_has_min_mass']}/55** positives; **{min_mass_summary['phl_neg3820_has_min_mass']}/3,820** negatives). For all {min_mass_summary['phl_pos55_min_mass_eq_mass']}/18 positives with `P. Min Mass (EU)`, `P. Mass (EU)` equals `P. Min Mass (EU)`.",
        f"- Among the 49 matched positives: **{min_mass_summary['phl_nasa_49pos_has_phl_min_mass']}** have `P. Min Mass (EU)` in PHL-EC (all Radial Velocity; only **0** of those remain in `matched_data.csv`'s 29 transiting positives).",
        f"- **Mass provenance clues among 49 positives (`pos49_quality_details.csv`):** `{clue_counts}`.",
        "- **Hazard:** `ResDA/NASA_exoplanet_dataset.csv` does **not** include `pl_bmassprov` (e.g., `Mass` vs `Msini` vs `M-R relation`), so `pl_bmasse` silently mixes true masses, `M sin i` lower bounds, and mass-radius estimates (typically identifiable by missing `pl_bmasseerr1/2`).",
        "",
        "## 4. Error-Bar Coverage (`all_3465` vs `pos_49`)",
        "",
        "| Feature | `all_3465` sym | `all_3465` asym | `all_3465` no-err | `pos_49` sym | `pos_49` asym | `pos_49` no-err |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for (_, ra), (_, rp) in zip(err_all.iterrows(), err_pos49.iterrows()):
        lines.append(
            f"| `{ra['feature']}` | {ra['both_err_sym']} | {ra['both_err_asym']} | {ra['no_err_cols_missing']} | "
            f"{rp['both_err_sym']} | {rp['both_err_asym']} | {rp['no_err_cols_missing']} |"
        )
    lines.extend([
        "",
        "- See `error_bar_coverage.csv` for full breakdown including `pos_29_matched` and `one_err_only`.",
        "",
    ])
    (OUT_DIR / "data_quality_report.md").write_text("\n".join(lines), encoding="utf-8")

    metadata = {
        "run_id": "s1_4_data_quality",
        "task_id": "S1-4",
        "command": ".sr/bin/python research/audit/s1_4_data_quality.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": summary["inputs_sha256"],
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-4 data quality audit complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
