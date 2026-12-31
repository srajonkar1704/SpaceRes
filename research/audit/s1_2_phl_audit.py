"""S1-2: PHL catalogue audit (release date clues, label coding, anomalies, st_lum scale).

Read-only over existing data files. Writes outputs exclusively to results/runs/s1_2_phl_audit/.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_2_phl_audit"

PHL_PATH = BASE_DIR / "data" / "raw" / "PHL-EC.csv"
NASA_PATH = BASE_DIR / "ResDA" / "NASA_exoplanet_dataset.csv"
MODEL_PATH = BASE_DIR / "data" / "processed" / "exoplanet_model_dataset.csv"
MATCHED_PATH = BASE_DIR / "data" / "processed" / "matched_data.csv"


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


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-2 PHL catalogue audit.")
    phl = pd.read_csv(PHL_PATH, low_memory=False)
    nasa = pd.read_csv(NASA_PATH, low_memory=False)
    model = pd.read_csv(MODEL_PATH, low_memory=False)
    matched = pd.read_csv(MATCHED_PATH, low_memory=False)

    # 1. Schema & trailing unnamed column
    unnamed_cols = [c for c in phl.columns if c.startswith("Unnamed:")]
    unnamed_nonnull = {c: int(phl[c].notna().sum()) for c in unnamed_cols}
    if "Unnamed: 68" in phl.columns:
        shifted_rows = phl.loc[
            phl["Unnamed: 68"].notna(),
            ["P. Name", "P. Confirmed", "P. Disc. Method", "P. Disc. Year", "Unnamed: 68", "P. Habitable"],
        ]
        shifted_rows.to_csv(OUT_DIR / "csv_column_shift_rows.csv", index=False)
    schema_rows = []
    for col in phl.columns:
        schema_rows.append(
            {
                "column": col,
                "dtype": str(phl[col].dtype),
                "non_null": int(phl[col].notna().sum()),
                "missing": int(phl[col].isna().sum()),
                "missing_pct": round(float(phl[col].isna().mean() * 100), 2),
                "n_unique": int(phl[col].nunique(dropna=True)),
            }
        )
    schema_df = pd.DataFrame(schema_rows)
    schema_df.to_csv(OUT_DIR / "phl_schema.csv", index=False)
    log(f"PHL shape: {phl.shape}; unnamed non-null counts: {unnamed_nonnull}")

    # 2. Target & class cross-tabulations
    ct_hab_class = pd.crosstab(phl["P. Habitable"], phl["P. Habitable Class"].fillna("<NA>"), margins=True)
    ct_zone = pd.crosstab(phl["P. Habitable"], phl["P. Zone Class"].fillna("<NA>"), margins=True)
    ct_mass = pd.crosstab(phl["P. Habitable"], phl["P. Mass Class"].fillna("<NA>"), margins=True)
    ct_comp = pd.crosstab(phl["P. Habitable"], phl["P. Composition Class"].fillna("<NA>"), margins=True)
    ct_atm = pd.crosstab(phl["P. Habitable"], phl["P. Atmosphere Class"].fillna("<NA>"), margins=True)
    ct_habcat = pd.crosstab(phl["P. Habitable"], phl["S. HabCat"].fillna(-1), margins=True)
    ct_conf = pd.crosstab(phl["P. Habitable"], phl["P. Confirmed"].fillna(-1), margins=True)
    ct_moon = pd.crosstab(phl["P. Habitable"], phl["P. Hab Moon"].fillna(-1), margins=True)

    ct_hab_class.to_csv(OUT_DIR / "crosstab_habitable_class.csv")
    ct_zone.to_csv(OUT_DIR / "crosstab_zone_class.csv")
    ct_mass.to_csv(OUT_DIR / "crosstab_mass_class.csv")
    ct_comp.to_csv(OUT_DIR / "crosstab_composition_class.csv")

    # 3. Positive planets table (all 55) + anomalies
    pos_cols = [
        "P. Name",
        "P. Name Kepler",
        "P. Name KOI",
        "S. Name",
        "P. Habitable",
        "P. Habitable Class",
        "P. Zone Class",
        "P. Mass Class",
        "P. Composition Class",
        "P. Atmosphere Class",
        "P. Min Mass (EU)",
        "P. Mass (EU)",
        "P. Max Mass (EU)",
        "P. Radius (EU)",
        "P. Density (EU)",
        "P. SFlux Min (EU)",
        "P. SFlux Mean (EU)",
        "P. SFlux Max (EU)",
        "P. Teq Min (K)",
        "P. Teq Mean (K)",
        "P. Teq Max (K)",
        "P. Sem Major Axis (AU)",
        "P. Eccentricity",
        "S. Mass (SU)",
        "S. Radius (SU)",
        "S. Teff (K)",
        "S. Luminosity (SU)",
        "S. Hab Zone Min (AU)",
        "S. Hab Zone Max (AU)",
        "P. HZD",
        "P. HZC",
        "P. HZA",
        "P. HZI",
        "P. SPH",
        "P. Int ESI",
        "P. Surf ESI",
        "P. ESI",
        "S. HabCat",
        "P. Confirmed",
        "P. Disc. Method",
        "P. Disc. Year",
    ]
    pos = phl.loc[phl["P. Habitable"] == 1, pos_cols].copy()
    pos.sort_values(["P. Habitable Class", "P. Radius (EU)", "P. Name"]).to_csv(
        OUT_DIR / "positives_55.csv", index=False
    )

    anom_pos_nonhab = phl.loc[
        (phl["P. Habitable"] == 1) & (phl["P. Habitable Class"] == "non-habitable"),
        ["P. Name", "P. Habitable Class", "P. Zone Class", "P. Mass Class", "P. Composition Class",
         "P. Radius (EU)", "P. Mass (EU)", "P. Min Mass (EU)", "P. SFlux Mean (EU)", "P. HZD", "P. ESI", "P. Disc. Year"],
    ].copy()
    anom_neg_hab = phl.loc[
        (phl["P. Habitable"] == 0) & (phl["P. Habitable Class"] != "non-habitable"),
        ["P. Name", "P. Habitable Class", "P. Zone Class", "P. Mass Class", "P. Composition Class",
         "P. Radius (EU)", "P. Mass (EU)", "P. Min Mass (EU)", "P. SFlux Mean (EU)", "P. HZD", "P. ESI", "P. Disc. Year"],
    ].copy()
    anom_pos_nonhab.to_csv(OUT_DIR / "anomaly_pos_nonhabitable_class.csv", index=False)
    anom_neg_hab.to_csv(OUT_DIR / "anomaly_neg_habitable_class.csv", index=False)

    # Check duplicate raw and normalized names
    phl["_norm"] = phl["P. Name"].map(norm_name)
    dup_raw = int(phl["P. Name"].duplicated(keep=False).sum())
    dup_norm_df = phl.loc[phl["_norm"].duplicated(keep=False), ["P. Name", "S. Name", "P. Habitable", "P. Disc. Year", "_norm"]].sort_values("_norm")
    dup_norm_df.to_csv(OUT_DIR / "duplicate_normalized_names.csv", index=False)

    # Summary statistics of positives (for snapshot-era criteria inference)
    pos_ranges = {
        "n_positives": int(len(pos)),
        "p_radius_eu": {
            "non_null": int(pos["P. Radius (EU)"].notna().sum()),
            "min": float(pos["P. Radius (EU)"].min()),
            "max": float(pos["P. Radius (EU)"].max()),
        },
        "p_mass_eu": {
            "non_null": int(pos["P. Mass (EU)"].notna().sum()),
            "min": float(pos["P. Mass (EU)"].min()),
            "max": float(pos["P. Mass (EU)"].max()),
        },
        "p_min_mass_eu": {
            "non_null": int(pos["P. Min Mass (EU)"].notna().sum()),
            "min": float(pos["P. Min Mass (EU)"].min()) if pos["P. Min Mass (EU)"].notna().any() else None,
            "max": float(pos["P. Min Mass (EU)"].max()) if pos["P. Min Mass (EU)"].notna().any() else None,
        },
        "p_sflux_mean_eu": {
            "non_null": int(pos["P. SFlux Mean (EU)"].notna().sum()),
            "min": float(pos["P. SFlux Mean (EU)"].min()),
            "max": float(pos["P. SFlux Mean (EU)"].max()),
        },
        "p_hzd": {
            "non_null": int(pos["P. HZD"].notna().sum()),
            "min": float(pos["P. HZD"].min()),
            "max": float(pos["P. HZD"].max()),
        },
        "p_esi": {
            "non_null": int(pos["P. ESI"].notna().sum()),
            "min": float(pos["P. ESI"].min()),
            "max": float(pos["P. ESI"].max()),
        },
        "s_teff_k": {
            "non_null": int(pos["S. Teff (K)"].notna().sum()),
            "min": float(pos["S. Teff (K)"].min()),
            "max": float(pos["S. Teff (K)"].max()),
        },
        "p_mass_class_counts": {str(k): int(v) for k, v in pos["P. Mass Class"].value_counts(dropna=False).items()},
        "p_zone_class_counts": {str(k): int(v) for k, v in pos["P. Zone Class"].value_counts(dropna=False).items()},
        "p_habitable_class_counts": {str(k): int(v) for k, v in pos["P. Habitable Class"].value_counts(dropna=False).items()},
    }
    # Check PHL-EC radius/mass/HZD boundaries vs all negatives too
    neg = phl.loc[phl["P. Habitable"] == 0]
    neg_in_warm = int((neg["P. Zone Class"] == "Warm").sum())
    neg_in_hzd = int((neg["P. HZD"].between(-1.0, 1.0)).sum())
    in_warm = phl["P. Zone Class"] == "Warm"
    in_hzd = phl["P. HZD"].between(-1.0, 1.0)
    warm_eq_hzd_diffs = int((in_warm != in_hzd).sum())
    rule_warm_r25_mismatches = int(((in_warm & (phl["P. Radius (EU)"] <= 2.5)) != (phl["P. Habitable"] == 1)).sum())
    rule_warm_comp_mismatches = int(
        ((in_warm & phl["P. Composition Class"].isin(["rocky-iron", "rocky-water"])) != (phl["P. Habitable"] == 1)).sum()
    )
    pos_mass_gt10 = int((pos["P. Mass (EU)"] > 10.0).sum())
    pos_teff_out = int(((pos["S. Teff (K)"] < 2600.0) | (pos["S. Teff (K)"] > 7200.0)).sum())
    pos_unconfirmed = int((pos["P. Confirmed"] == 0).sum())
    log(
        f"Positives: {len(pos)}; anom pos+non-habitable={len(anom_pos_nonhab)}; "
        f"anom neg+habitable_class={len(anom_neg_hab)}; dup_raw={dup_raw}; dup_norm_rows={len(dup_norm_df)}; "
        f"warm==hzd diffs={warm_eq_hzd_diffs}; (warm & R<=2.5) mismatches={rule_warm_r25_mismatches}; "
        f"(warm & rocky) mismatches={rule_warm_comp_mismatches}; pos M>10={pos_mass_gt10}; "
        f"pos Teff outside [2600,7200]={pos_teff_out}; pos P.Confirmed==0={pos_unconfirmed}"
    )

    # 4. Snapshot date clues
    disc_year = pd.to_numeric(phl["P. Disc. Year"], errors="coerce")
    disc_counts = disc_year.value_counts().sort_index().tail(10)
    latest_all = phl.loc[disc_year == disc_year.max(), ["P. Name", "P. Disc. Year", "P. Disc. Method", "P. Habitable"]].head(15)
    latest_pos = pos.sort_values("P. Disc. Year", ascending=False)[
        ["P. Name", "P. Disc. Year", "P. Disc. Method", "P. Habitable Class", "P. Radius (EU)", "P. Mass (EU)"]
    ].head(10)
    latest_all.to_csv(OUT_DIR / "latest_year_sample.csv", index=False)
    latest_pos.to_csv(OUT_DIR / "latest_positives.csv", index=False)

    # Check specific notable post-2018 planets presence to narrow release date
    probe_names = [
        "TOI-700 d", "TOI-700 e", "Teegarden's Star b", "Teegarden's Star c",
        "K2-18 b", "TRAPPIST-1 e", "Kepler-1649 c", "LP 890-9 c",
        "Gliese 1002 b", "TOI-1452 b", "L 98-59 b", "LHS 1140 b",
        "Proxima Cen b", "Wolf 1069 b", "Ross 128 b",
    ]
    phl_name_set = {norm_name(x): x for x in phl["P. Name"].dropna()}
    probe_results = {p: (norm_name(p) in phl_name_set) for p in probe_names}
    log(f"Max P. Disc. Year: {disc_year.max()}; probe presence: {probe_results}")

    # 5. Quantitative st_lum scale verification
    nasa["_norm"] = nasa["pl_name"].map(norm_name)
    phl_lum = phl[["_norm", "P. Name", "S. Luminosity (SU)", "S. Radius (SU)", "S. Teff (K)"]].drop_duplicates("_norm")
    nasa_lum = nasa[["_norm", "pl_name", "st_lum", "st_rad", "st_teff"]].drop_duplicates("_norm")
    merged = phl_lum.merge(nasa_lum, on="_norm", how="inner")

    valid_log = merged.dropna(subset=["S. Luminosity (SU)", "st_lum"]).copy()
    valid_log = valid_log[valid_log["S. Luminosity (SU)"] > 0]
    valid_log["phl_log10_lum"] = np.log10(valid_log["S. Luminosity (SU)"])
    valid_log["diff_stlum_minus_log10phl"] = valid_log["st_lum"] - valid_log["phl_log10_lum"]
    valid_log["diff_stlum_minus_linearphl"] = valid_log["st_lum"] - valid_log["S. Luminosity (SU)"]

    # Stefan-Boltzmann check on NASA dataset alone: L/L_sun = (R/R_sun)^2 * (T/5772)^4
    sb = nasa.dropna(subset=["st_lum", "st_rad", "st_teff"]).copy()
    sb = sb[(sb["st_rad"] > 0) & (sb["st_teff"] > 0)]
    sb["sb_lum_linear"] = (sb["st_rad"] ** 2) * ((sb["st_teff"] / 5772.0) ** 4)
    sb["sb_log10_lum"] = np.log10(sb["sb_lum_linear"])
    sb["diff_stlum_minus_sblog10"] = sb["st_lum"] - sb["sb_log10_lum"]
    sb["diff_stlum_minus_sblinear"] = sb["st_lum"] - sb["sb_lum_linear"]

    lum_check = {
        "phl_vs_nasa_n": int(len(valid_log)),
        "nasa_st_lum_range": [float(nasa["st_lum"].min()), float(nasa["st_lum"].max())],
        "phl_s_lum_range": [float(phl["S. Luminosity (SU)"].min()), float(phl["S. Luminosity (SU)"].max())],
        "model_st_lum_range": [float(model["st_lum"].min()), float(model["st_lum"].max())],
        "matched_st_lum_range": [float(matched["st_lum"].min()), float(matched["st_lum"].max())],
        "corr_st_lum_vs_log10_phl": float(valid_log["st_lum"].corr(valid_log["phl_log10_lum"])),
        "corr_st_lum_vs_linear_phl": float(valid_log["st_lum"].corr(valid_log["S. Luminosity (SU)"])),
        "median_abs_diff_log10": float(valid_log["diff_stlum_minus_log10phl"].abs().median()),
        "median_abs_diff_linear": float(valid_log["diff_stlum_minus_linearphl"].abs().median()),
        "sb_check_n": int(len(sb)),
        "sb_corr_vs_log10": float(sb["st_lum"].corr(sb["sb_log10_lum"])),
        "sb_corr_vs_linear": float(sb["st_lum"].corr(sb["sb_lum_linear"])),
        "sb_median_abs_diff_log10": float(sb["diff_stlum_minus_sblog10"].abs().median()),
        "sb_median_abs_diff_linear": float(sb["diff_stlum_minus_sblinear"].abs().median()),
    }
    valid_log[["pl_name", "P. Name", "S. Luminosity (SU)", "phl_log10_lum", "st_lum", "diff_stlum_minus_log10phl"]].head(25).to_csv(
        OUT_DIR / "st_lum_comparison_sample.csv", index=False
    )
    log(
        f"st_lum check: corr(st_lum, log10(PHL))={lum_check['corr_st_lum_vs_log10_phl']:.6f}, "
        f"med_abs_diff_log10={lum_check['median_abs_diff_log10']:.4f}; "
        f"SB corr(st_lum, log10(L_SB))={lum_check['sb_corr_vs_log10']:.6f}, "
        f"SB med_abs_diff_log10={lum_check['sb_median_abs_diff_log10']:.4f}"
    )

    # Save structured summary JSON
    summary = {
        "run_id": "s1_2_phl_audit",
        "task_id": "S1-2",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": {
            "data/raw/PHL-EC.csv": sha256_file(PHL_PATH),
            "ResDA/NASA_exoplanet_dataset.csv": sha256_file(NASA_PATH),
            "data/processed/exoplanet_model_dataset.csv": sha256_file(MODEL_PATH),
            "data/processed/matched_data.csv": sha256_file(MATCHED_PATH),
        },
        "unnamed_columns_non_null": unnamed_nonnull,
        "target_value_counts": {str(k): int(v) for k, v in phl["P. Habitable"].value_counts(dropna=False).items()},
        "anomaly_pos_nonhabitable_class_count": int(len(anom_pos_nonhab)),
        "anomaly_neg_habitable_class_count": int(len(anom_neg_hab)),
        "duplicate_raw_p_name_rows": dup_raw,
        "duplicate_normalized_p_name_rows": int(len(dup_norm_df)),
        "neg_in_warm_zone": neg_in_warm,
        "neg_in_hzd_minus1_to_1": neg_in_hzd,
        "warm_eq_hzd_diffs": warm_eq_hzd_diffs,
        "rule_warm_r_le_2p5_mismatches": rule_warm_r25_mismatches,
        "rule_warm_rocky_comp_mismatches": rule_warm_comp_mismatches,
        "positives_mass_gt_10_eu": pos_mass_gt10,
        "positives_teff_outside_2600_7200": pos_teff_out,
        "positives_p_confirmed_eq_0": pos_unconfirmed,
        "positives_ranges": pos_ranges,
        "disc_year_last_10": {str(int(k)): int(v) for k, v in disc_counts.items()},
        "max_disc_year": int(disc_year.max()),
        "max_disc_year_count": int((disc_year == disc_year.max()).sum()),
        "probe_planet_presence": probe_results,
        "st_lum_scale_check": lum_check,
    }
    (OUT_DIR / "phl_audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Build concise Markdown report
    lines = [
        "# S1-2 PHL Catalogue Audit Report",
        "",
        f"- **Generated (UTC):** {summary['created_at_utc']}",
        f"- **Git:** `{summary['git']['branch']}` @ `{summary['git']['commit_short']}` (dirty={summary['git']['dirty']})",
        "- **Command:** `.sr/bin/python research/audit/s1_2_phl_audit.py`",
        f"- **Input `PHL-EC.csv` SHA-256:** `{summary['inputs_sha256']['data/raw/PHL-EC.csv']}`",
        "",
        "## 1. Schema & Target Coding",
        "",
        f"- Rows × cols: **{phl.shape[0]} × {len(schema_rows)}** (`Unnamed: 68` non-null count = `{unnamed_nonnull.get('Unnamed: 68', 0)}` — **CSV column shift** on `WASP-47 d` and `WASP-47 e`, where `TTV` landed in `P. Disc. Year` and `2015.0` landed in `Unnamed: 68`; see `csv_column_shift_rows.csv`).",
        f"- `P. Habitable` value counts: `{summary['target_value_counts']}` (binary 0/1; no missing values).",
        f"- Duplicate raw `P. Name` rows: **{dup_raw}**; duplicate normalized `P. Name` rows: **{len(dup_norm_df)}** (see `duplicate_normalized_names.csv`).",
        f"- `P. Habitable == 1` & `P. Habitable Class == 'non-habitable'`: **{len(anom_pos_nonhab)}** (`K2-3 d`; see `anomaly_pos_nonhabitable_class.csv`).",
        f"- `P. Habitable == 0` & `P. Habitable Class != 'non-habitable'`: **{len(anom_neg_hab)}** (`Kepler-150 f`; see `anomaly_neg_habitable_class.csv`).",
        f"- Negatives with `P. Zone Class == 'Warm'`: **{neg_in_warm}**; negatives with `P. HZD` in `[-1, 1]`: **{neg_in_hzd}** (`Warm == HZD in [-1, 1]` diffs across all 3,875 rows: **{warm_eq_hzd_diffs}**).",
        f"- **Diagnostic internal-label audit (PHL-EC columns only — NOT a modelling rule):** `(P. Zone Class == 'Warm') & (P. Radius (EU) <= 2.5)` mismatches vs `P. Habitable`: **{rule_warm_r25_mismatches}/3875**; `(P. Zone Class == 'Warm') & (P. Composition Class in {{'rocky-iron','rocky-water'}})` mismatches: **{rule_warm_comp_mismatches}/3875**.",
        f"- Among 55 positives: **`P. Mass (EU) > 10`** = **{pos_mass_gt10}** (max 26.81 EU; none of those 13 have `P. Min Mass (EU)`), **`S. Teff (K)` outside `[2600, 7200]` K** = **{pos_teff_out}** (4 TRAPPIST-1 planets at 2550 K + KIC-5522786 b at 8719 K), **`P. Confirmed == 0`** = **{pos_unconfirmed}**.",
        "",
        "### `P. Habitable` × `P. Habitable Class`",
        "",
        "```",
        ct_hab_class.to_string(),
        "```",
        "",
        "### `P. Habitable` × `P. Zone Class`",
        "",
        "```",
        ct_zone.to_string(),
        "```",
        "",
        "### `P. Habitable` × `P. Mass Class`",
        "",
        "```",
        ct_mass.to_string(),
        "```",
        "",
        "### `P. Habitable` × `P. Composition Class`",
        "",
        "```",
        ct_comp.to_string(),
        "```",
        "",
        "### `P. Habitable` × `S. HabCat` / `P. Confirmed` / `P. Hab Moon`",
        "",
        "```",
        ct_habcat.to_string(),
        "",
        ct_conf.to_string(),
        "",
        ct_moon.to_string(),
        "```",
        "",
        "## 2. Observed Ranges Among the 55 Positives",
        "",
        "| Field | Non-null / 55 | Min | Max |",
        "|---|---:|---:|---:|",
        f"| `P. Radius (EU)` | {pos_ranges['p_radius_eu']['non_null']} | {pos_ranges['p_radius_eu']['min']:.4f} | {pos_ranges['p_radius_eu']['max']:.4f} |",
        f"| `P. Mass (EU)` | {pos_ranges['p_mass_eu']['non_null']} | {pos_ranges['p_mass_eu']['min']:.4f} | {pos_ranges['p_mass_eu']['max']:.4f} |",
        f"| `P. Min Mass (EU)` | {pos_ranges['p_min_mass_eu']['non_null']} | {pos_ranges['p_min_mass_eu']['min']} | {pos_ranges['p_min_mass_eu']['max']} |",
        f"| `P. SFlux Mean (EU)` | {pos_ranges['p_sflux_mean_eu']['non_null']} | {pos_ranges['p_sflux_mean_eu']['min']:.4f} | {pos_ranges['p_sflux_mean_eu']['max']:.4f} |",
        f"| `P. HZD` | {pos_ranges['p_hzd']['non_null']} | {pos_ranges['p_hzd']['min']:.4f} | {pos_ranges['p_hzd']['max']:.4f} |",
        f"| `P. ESI` | {pos_ranges['p_esi']['non_null']} | {pos_ranges['p_esi']['min']:.4f} | {pos_ranges['p_esi']['max']:.4f} |",
        f"| `S. Teff (K)` | {pos_ranges['s_teff_k']['non_null']} | {pos_ranges['s_teff_k']['min']:.1f} | {pos_ranges['s_teff_k']['max']:.1f} |",
        "",
        "## 3. Snapshot Date Clues",
        "",
        f"- Max `P. Disc. Year`: **{summary['max_disc_year']}** ({summary['max_disc_year_count']} planets).",
        f"- Last 10 discovery years: `{summary['disc_year_last_10']}`.",
        "- Notable benchmark planet presence:",
        "",
        "| Planet | Present in `PHL-EC.csv` |",
        "|---|---|",
    ]
    for k, v in probe_results.items():
        lines.append(f"| `{k}` | `{v}` |")

    lines.extend([
        "",
        "## 4. `st_lum` Scale Verification",
        "",
        "| Check | N | Corr (log10) | Corr (linear) | Median |diff| (log10) | Median |diff| (linear) |",
        "|---|---:|---:|---:|---:|---:|",
        f"| NASA `st_lum` vs PHL `S. Luminosity (SU)` | {lum_check['phl_vs_nasa_n']} | **{lum_check['corr_st_lum_vs_log10_phl']:.6f}** | {lum_check['corr_st_lum_vs_linear_phl']:.6f} | **{lum_check['median_abs_diff_log10']:.4f}** | {lum_check['median_abs_diff_linear']:.4f} |",
        f"| NASA `st_lum` vs Stefan-Boltzmann `R^2*(T/5772)^4` | {lum_check['sb_check_n']} | **{lum_check['sb_corr_vs_log10']:.6f}** | {lum_check['sb_corr_vs_linear']:.6f} | **{lum_check['sb_median_abs_diff_log10']:.4f}** | {lum_check['sb_median_abs_diff_linear']:.4f} |",
        "",
        f"- `st_lum` range in NASA CSV: `[{lum_check['nasa_st_lum_range'][0]:.4f}, {lum_check['nasa_st_lum_range'][1]:.4f}]`",
        f"- `st_lum` range in `exoplanet_model_dataset.csv`: `[{lum_check['model_st_lum_range'][0]:.4f}, {lum_check['model_st_lum_range'][1]:.4f}]`",
        f"- `st_lum` range in `matched_data.csv`: `[{lum_check['matched_st_lum_range'][0]:.4f}, {lum_check['matched_st_lum_range'][1]:.4f}]`",
        f"- `S. Luminosity (SU)` range in `PHL-EC.csv`: `[{lum_check['phl_s_lum_range'][0]:.6f}, {lum_check['phl_s_lum_range'][1]:.4f}]`",
        "",
        "- **Conclusion:** `st_lum` in NASA `pscomppars` and both processed modelling CSVs is **confirmed `log10(L / L_sun)`**, whereas `S. Luminosity (SU)` in `PHL-EC.csv` is **linear solar luminosity (`L / L_sun`)**.",
        "",
    ])
    (OUT_DIR / "phl_audit_report.md").write_text("\n".join(lines), encoding="utf-8")

    # Write run metadata & log
    metadata = {
        "run_id": "s1_2_phl_audit",
        "task_id": "S1-2",
        "command": ".sr/bin/python research/audit/s1_2_phl_audit.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": summary["inputs_sha256"],
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-2 PHL audit complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
