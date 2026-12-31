"""S1-3: Trace all 55 PHL positives (and negative counts) through the matching pipeline.

Checks normalized-name matching, alias rescue possibilities, missingness drops in
exoplanet_model_dataset -> matched_data, duplicate/collision risks, and physical
discrepancy checks for potential false matches.

Read-only over existing data files. Writes exclusively to results/runs/s1_3_matching_trace/.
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
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_3_matching_trace"

PHL_PATH = BASE_DIR / "data" / "raw" / "PHL-EC.csv"
NASA_PATH = BASE_DIR / "ResDA" / "NASA_exoplanet_dataset.csv"
TSM_PATH = BASE_DIR / "data" / "processed" / "tsm_validated_candidates.csv"
MODEL_PATH = BASE_DIR / "data" / "processed" / "exoplanet_model_dataset.csv"
MATCHED_PATH = BASE_DIR / "data" / "processed" / "matched_data.csv"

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
MATCH_COLS = ["hostname"] + ENV_FEATURES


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


def make_key(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    """Create a string composite key rounding floats to 10 sig figs for robust tracing."""
    parts = []
    for c in cols:
        if pd.api.types.is_numeric_dtype(df[c]):
            parts.append(df[c].map(lambda x: "NA" if pd.isna(x) else f"{float(x):.10g}"))
        else:
            parts.append(df[c].fillna("NA").astype(str))
    key = parts[0]
    for p in parts[1:]:
        key = key + "|" + p
    return key


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-3 matching and lost-positives trace.")

    phl = pd.read_csv(PHL_PATH, low_memory=False)
    nasa = pd.read_csv(NASA_PATH, low_memory=False)
    tsm = pd.read_csv(TSM_PATH, low_memory=False)
    model = pd.read_csv(MODEL_PATH, low_memory=False)
    matched = pd.read_csv(MATCHED_PATH, low_memory=False)

    # Normalized keys
    phl["_norm"] = phl["P. Name"].map(norm_name)
    phl["_norm_kepler"] = phl["P. Name Kepler"].map(norm_name)
    phl["_norm_koi"] = phl["P. Name KOI"].map(norm_name)
    nasa["_norm"] = nasa["pl_name"].map(norm_name)
    tsm["_norm"] = tsm["pl_name"].map(norm_name)

    nasa_by_norm = nasa.set_index("_norm", drop=False)
    tsm_by_norm = tsm.set_index("_norm", drop=False)

    # Check duplicate normalized names across catalogues
    dup_phl = int(phl["_norm"].duplicated(keep=False).sum())
    dup_nasa = int(nasa["_norm"].duplicated(keep=False).sum())
    dup_tsm = int(tsm["_norm"].duplicated(keep=False).sum())
    dup_model_rows = int(model.duplicated(keep=False).sum())
    dup_model_keys = int(model.duplicated(subset=MATCH_COLS, keep=False).sum())
    dup_matched_keys = int(matched.duplicated(subset=MATCH_COLS, keep=False).sum())
    dup_model_df = model.loc[model.duplicated(subset=MATCH_COLS, keep=False)].sort_values("hostname")
    dup_model_df.to_csv(OUT_DIR / "model_duplicate_keys.csv", index=False)

    log(
        f"Duplicates: phl_norm={dup_phl}, nasa_norm={dup_nasa}, tsm_norm={dup_tsm}, "
        f"model_exact_rows={dup_model_rows}, model_match_cols={dup_model_keys}, matched_match_cols={dup_matched_keys}"
    )

    # Reconstruct model_data exact match mapping to matched_data
    model_dedup = model.drop_duplicates().copy()
    model_complete = model_dedup.dropna(subset=MATCH_COLS).copy()
    tsm_complete = tsm.dropna(subset=MATCH_COLS).copy()

    # Exact float key matching to mimic notebook merge
    matched_keys = set(make_key(matched, MATCH_COLS))
    tsm_complete_keys = set(make_key(tsm_complete, MATCH_COLS))
    model_key_series = make_key(model, MATCH_COLS)
    nasa_key_series = make_key(nasa, MATCH_COLS)
    nasa["_comp_key"] = nasa_key_series
    nasa_by_norm = nasa.set_index("_norm", drop=False)

    # Map model rows -> matched status
    model["_in_matched"] = model_key_series.isin(matched_keys)
    model["_in_tsm_complete"] = model_key_series.isin(tsm_complete_keys)
    model["_complete_12"] = model[MATCH_COLS].notna().all(axis=1)

    # Check exact reproduction of notebook counts
    repro_merge = model_complete.merge(
        tsm_complete[MATCH_COLS + ["calculated_tsm"]],
        on=MATCH_COLS,
        how="inner",
        validate="one_to_one",
    )
    log(
        f"Notebook reproduction check: model_rows={len(model)}, model_dedup={len(model_dedup)}, "
        f"model_complete={len(model_complete)}, tsm_complete={len(tsm_complete)}, "
        f"repro_merge={len(repro_merge)} (pos={int(repro_merge['p_habitable'].sum())}), "
        f"actual_matched={len(matched)} (pos={int(matched['p_habitable'].sum())})"
    )

    # Check negative & positive funnel across all 3,875 PHL rows
    phl["_in_nasa_norm"] = phl["_norm"].isin(nasa_by_norm.index)
    phl["_in_nasa_kepler"] = (phl["_norm_kepler"] != "") & phl["_norm_kepler"].isin(nasa_by_norm.index)
    phl["_in_nasa_koi"] = (phl["_norm_koi"] != "") & phl["_norm_koi"].isin(nasa_by_norm.index)
    phl["_in_tsm_norm"] = phl["_norm"].isin(tsm_by_norm.index)

    # Trace PHL -> model_dataset (via NASA composite key, since model_dataset dropped pl_name)
    # Build lookup from (hostname, 12 features) key in model_dataset
    model_by_key_count = model_key_series.value_counts().to_dict()
    phl_to_nasa_comp_key = phl["_norm"].map(nasa_by_norm["_comp_key"])
    phl["_in_model_via_nasa_key"] = phl_to_nasa_comp_key.isin(set(model_key_series))
    phl["_in_matched_via_nasa_key"] = phl_to_nasa_comp_key.isin(matched_keys)

    # Funnel summary
    funnel = {
        "phl_total": int(len(phl)),
        "phl_pos": int((phl["P. Habitable"] == 1).sum()),
        "phl_neg": int((phl["P. Habitable"] == 0).sum()),
        "in_nasa_norm_total": int(phl["_in_nasa_norm"].sum()),
        "in_nasa_norm_pos": int((phl["_in_nasa_norm"] & (phl["P. Habitable"] == 1)).sum()),
        "in_nasa_norm_neg": int((phl["_in_nasa_norm"] & (phl["P. Habitable"] == 0)).sum()),
        "in_model_csv_total": int(len(model)),
        "in_model_csv_pos": int((model["p_habitable"] == 1).sum()),
        "in_model_csv_neg": int((model["p_habitable"] == 0).sum()),
        "in_model_via_nasa_key_total": int(phl["_in_model_via_nasa_key"].sum()),
        "in_model_via_nasa_key_pos": int((phl["_in_model_via_nasa_key"] & (phl["P. Habitable"] == 1)).sum()),
        "in_tsm_norm_total": int(phl["_in_tsm_norm"].sum()),
        "in_tsm_norm_pos": int((phl["_in_tsm_norm"] & (phl["P. Habitable"] == 1)).sum()),
        "model_complete_12_total": int(len(model_complete)),
        "model_complete_12_pos": int((model_complete["p_habitable"] == 1).sum()),
        "matched_csv_total": int(len(matched)),
        "matched_csv_pos": int((matched["p_habitable"] == 1).sum()),
        "matched_csv_neg": int((matched["p_habitable"] == 0).sum()),
        "in_matched_via_nasa_key_pos": int((phl["_in_matched_via_nasa_key"] & (phl["P. Habitable"] == 1)).sum()),
    }
    log(f"Funnel: {funnel}")

    # Trace EVERY SINGLE ONE of the 55 PHL positives
    pos_phl = phl.loc[phl["P. Habitable"] == 1].copy().sort_values("P. Name")
    trace_rows = []
    for _, row in pos_phl.iterrows():
        nkey = row["_norm"]
        p_name = row["P. Name"]
        in_nasa = nkey in nasa_by_norm.index
        kepler_alias_hit = (row["_norm_kepler"] != "") and (row["_norm_kepler"] in nasa_by_norm.index)
        koi_alias_hit = (row["_norm_koi"] != "") and (row["_norm_koi"] in nasa_by_norm.index)
        in_tsm = nkey in tsm_by_norm.index

        nasa_pl_name = ""
        nasa_host = ""
        missing_in_nasa_12: list[str] = []
        in_model = False
        in_matched = False
        drop_stage = ""
        drop_reason = ""
        rade_ratio = np.nan
        period_ratio = np.nan

        if in_nasa:
            nrow = nasa_by_norm.loc[nkey]
            nasa_pl_name = str(nrow["pl_name"])
            nasa_host = str(nrow["hostname"])
            comp_key = str(nrow["_comp_key"])
            in_model = comp_key in model_by_key_count
            in_matched = comp_key in matched_keys
            missing_in_nasa_12 = [c for c in ENV_FEATURES if pd.isna(nrow[c])]

            # Physical cross-check (false-match guard)
            if pd.notna(row["P. Radius (EU)"]) and pd.notna(nrow["pl_rade"]) and row["P. Radius (EU)"] > 0:
                rade_ratio = float(nrow["pl_rade"] / row["P. Radius (EU)"])
            if pd.notna(row["P. Period (days)"]) and pd.notna(nrow["pl_orbper"]) and row["P. Period (days)"] > 0:
                period_ratio = float(nrow["pl_orbper"] / row["P. Period (days)"])

            if in_matched:
                drop_stage = "RETAINED"
                drop_reason = "retained in matched_data.csv"
            elif not in_model:
                drop_stage = "NASA_TO_MODEL"
                drop_reason = "in NASA CSV but not in exoplanet_model_dataset.csv via composite key"
            elif missing_in_nasa_12:
                drop_stage = "MODEL_TO_MATCHED"
                if in_tsm:
                    drop_reason = f"incomplete 12 features in exact match: {', '.join(missing_in_nasa_12)}"
                else:
                    drop_reason = f"not in tsm_validated_candidates.csv AND incomplete 12 features: {', '.join(missing_in_nasa_12)}"
            elif not in_tsm:
                drop_stage = "MODEL_TO_MATCHED"
                drop_reason = "complete 12 features, but missing from tsm_validated_candidates.csv (non-transiting or missing sy_jmag/st_rad/pl_eqt)"
            else:
                drop_stage = "MODEL_TO_MATCHED"
                drop_reason = "present in both complete model and tsm CSVs but missed exact merge (check float rounding)"
        else:
            drop_stage = "PHL_TO_NASA"
            hints = []
            if kepler_alias_hit:
                hints.append(f"matches NASA via Kepler alias '{row['P. Name Kepler']}'")
            if koi_alias_hit:
                hints.append(f"matches NASA via KOI alias '{row['P. Name KOI']}'")
            if row["P. Confirmed"] == 0:
                hints.append("P. Confirmed == 0 in PHL-EC")
            drop_reason = "no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv" + (
                f" ({'; '.join(hints)})" if hints else ""
            )

        trace_rows.append(
            {
                "phl_name": p_name,
                "phl_host": row["S. Name"],
                "phl_kepler": "" if pd.isna(row["P. Name Kepler"]) else str(row["P. Name Kepler"]),
                "phl_koi": "" if pd.isna(row["P. Name KOI"]) else str(row["P. Name KOI"]),
                "phl_confirmed": int(row["P. Confirmed"]) if pd.notna(row["P. Confirmed"]) else -1,
                "phl_disc_method": "" if pd.isna(row["P. Disc. Method"]) else str(row["P. Disc. Method"]),
                "phl_habitable_class": row["P. Habitable Class"],
                "in_nasa_norm": in_nasa,
                "nasa_pl_name": nasa_pl_name,
                "nasa_host": nasa_host,
                "in_model_via_key": in_model,
                "in_tsm_norm": in_tsm,
                "in_matched_via_key": in_matched,
                "n_missing_in_12": len(missing_in_nasa_12),
                "missing_features_12": ";".join(missing_in_nasa_12),
                "nasa_over_phl_rade": round(rade_ratio, 4) if pd.notna(rade_ratio) else "",
                "nasa_over_phl_period": round(period_ratio, 6) if pd.notna(period_ratio) else "",
                "drop_stage": drop_stage,
                "drop_reason": drop_reason,
            }
        )

    trace_df = pd.DataFrame(trace_rows)
    trace_df.to_csv(OUT_DIR / "positives_55_trace.csv", index=False)
    log(f"Drop stage counts (55 positives): {trace_df['drop_stage'].value_counts().to_dict()}")

    # Check if any of the 6 dropped PHL->NASA positives appear in NASA under fuzzy/host search
    missing_6 = trace_df.loc[trace_df["drop_stage"] == "PHL_TO_NASA", ["phl_name", "phl_host", "phl_kepler", "phl_koi"]].copy()
    fuzzy_rows = []
    for _, mr in missing_6.iterrows():
        host_token = norm_name(mr["phl_host"]).replace("hd", "hd").strip()
        # Match by prefix of host name or digits
        letter = mr["phl_name"].strip().split()[-1] if mr["phl_name"].strip() else ""
        host_norm = norm_name(mr["phl_host"])
        cand = nasa.loc[nasa["hostname"].map(norm_name) == host_norm, ["pl_name", "hostname", "pl_orbper", "pl_rade", "pl_bmasse"]]
        if len(cand) == 0:
            # Try substring match on first numeric/name token without spaces
            prefix = re.sub(r"^(gj|gliese|hd|hip|koi|kepler|toi)", "", host_norm)
            if len(prefix) >= 3:
                cand = nasa.loc[
                    nasa["hostname"].map(norm_name).str.contains(re.escape(prefix), na=False),
                    ["pl_name", "hostname", "pl_orbper", "pl_rade", "pl_bmasse"],
                ].head(10)
        for _, cr in cand.iterrows():
            fuzzy_rows.append(
                {
                    "phl_name": mr["phl_name"],
                    "phl_host": mr["phl_host"],
                    "phl_kepler": mr["phl_kepler"],
                    "nasa_candidate": cr["pl_name"],
                    "nasa_host": cr["hostname"],
                    "nasa_orbper": cr["pl_orbper"],
                    "nasa_rade": cr["pl_rade"],
                    "nasa_bmasse": cr["pl_bmasse"],
                }
            )
    fuzzy_df = pd.DataFrame(fuzzy_rows)
    fuzzy_df.to_csv(OUT_DIR / "missing_6_alias_candidates.csv", index=False)

    # Check exploratory lead: all 49 positives in exoplanet_model_dataset.csv completeness
    pos_model = model.loc[model["p_habitable"] == 1].copy()
    lead_cols = ["pl_rade", "pl_bmasse", "pl_insol", "st_teff"]
    lead_missing = {c: int(pos_model[c].isna().sum()) for c in lead_cols}
    all_12_missing_pos = {c: int(pos_model[c].isna().sum()) for c in ENV_FEATURES}
    all_12_missing_neg = {c: int(model.loc[model["p_habitable"] == 0, c].isna().sum()) for c in ENV_FEATURES}
    log(f"Exploratory lead check (49 pos missing in {lead_cols}): {lead_missing}")
    log(f"All 12 features missing among 49 pos: {all_12_missing_pos}")

    # Physical false-match checks across ALL matched PHL<->NASA normalized pairs (3,465+)
    all_pairs = phl.loc[phl["_in_nasa_norm"], ["_norm", "P. Name", "S. Name", "P. Habitable", "P. Period (days)", "P. Radius (EU)", "P. Mass (EU)"]].merge(
        nasa[["_norm", "pl_name", "hostname", "pl_orbper", "pl_rade", "pl_bmasse"]],
        on="_norm",
        how="inner",
    )
    all_pairs["host_norm_eq"] = all_pairs["S. Name"].map(norm_name) == all_pairs["hostname"].map(norm_name)
    all_pairs["period_rel_diff"] = np.where(
        all_pairs["P. Period (days)"].notna() & all_pairs["pl_orbper"].notna() & (all_pairs["P. Period (days)"] > 0),
        np.abs(all_pairs["pl_orbper"] - all_pairs["P. Period (days)"]) / all_pairs["P. Period (days)"],
        np.nan,
    )
    all_pairs["rade_ratio"] = np.where(
        all_pairs["P. Radius (EU)"].notna() & all_pairs["pl_rade"].notna() & (all_pairs["P. Radius (EU)"] > 0),
        all_pairs["pl_rade"] / all_pairs["P. Radius (EU)"],
        np.nan,
    )
    suspect_host = all_pairs.loc[~all_pairs["host_norm_eq"]].copy()
    suspect_period = all_pairs.loc[all_pairs["period_rel_diff"] > 0.05].sort_values("period_rel_diff", ascending=False).copy()
    suspect_rade = all_pairs.loc[(all_pairs["rade_ratio"] < 0.5) | (all_pairs["rade_ratio"] > 2.0)].copy()

    suspect_host.to_csv(OUT_DIR / "check_host_name_mismatch.csv", index=False)
    suspect_period.to_csv(OUT_DIR / "check_period_mismatch_gt5pct.csv", index=False)
    suspect_rade.to_csv(OUT_DIR / "check_rade_ratio_outside_0p5_2.csv", index=False)

    log(
        f"False-match checks across {len(all_pairs)} normalized pairs: "
        f"host_norm_mismatch={len(suspect_host)}, period_diff>5%={len(suspect_period)}, rade_ratio_outside_[0.5,2]={len(suspect_rade)}"
    )

    # Extra-match check: exact vs normalized match counts
    exact_matches = int(phl["P. Name"].isin(set(nasa["pl_name"])).sum())
    norm_matches = int(len(all_pairs))
    extra_norm = phl.loc[
        phl["_in_nasa_norm"] & (~phl["P. Name"].isin(set(nasa["pl_name"]))),
        ["P. Name", "P. Habitable", "_norm"],
    ].merge(nasa[["_norm", "pl_name"]], on="_norm", how="left")
    extra_norm.to_csv(OUT_DIR / "normalized_only_matches.csv", index=False)

    # Check if any PHL negatives rescue via Kepler/KOI alias
    neg_kepler_rescue = int(((phl["P. Habitable"] == 0) & (~phl["_in_nasa_norm"]) & phl["_in_nasa_kepler"]).sum())
    neg_koi_rescue = int(((phl["P. Habitable"] == 0) & (~phl["_in_nasa_norm"]) & phl["_in_nasa_koi"]).sum())
    pos_kepler_rescue = int(((phl["P. Habitable"] == 1) & (~phl["_in_nasa_norm"]) & phl["_in_nasa_kepler"]).sum())
    pos_koi_rescue = int(((phl["P. Habitable"] == 1) & (~phl["_in_nasa_norm"]) & phl["_in_nasa_koi"]).sum())

    # Summary JSON
    summary = {
        "run_id": "s1_3_matching_trace",
        "task_id": "S1-3",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": {
            "data/raw/PHL-EC.csv": sha256_file(PHL_PATH),
            "ResDA/NASA_exoplanet_dataset.csv": sha256_file(NASA_PATH),
            "data/processed/tsm_validated_candidates.csv": sha256_file(TSM_PATH),
            "data/processed/exoplanet_model_dataset.csv": sha256_file(MODEL_PATH),
            "data/processed/matched_data.csv": sha256_file(MATCHED_PATH),
        },
        "funnel": funnel,
        "exact_vs_normalized": {
            "exact_matches": exact_matches,
            "normalized_matches": norm_matches,
            "normalized_only_count": int(len(extra_norm)),
        },
        "alias_rescue_counts": {
            "pos_kepler_rescue": pos_kepler_rescue,
            "pos_koi_rescue": pos_koi_rescue,
            "neg_kepler_rescue": neg_kepler_rescue,
            "neg_koi_rescue": neg_koi_rescue,
        },
        "duplicates": {
            "phl_norm": dup_phl,
            "nasa_norm": dup_nasa,
            "tsm_norm": dup_tsm,
            "model_exact_rows": dup_model_rows,
            "model_match_cols": dup_model_keys,
            "matched_match_cols": dup_matched_keys,
        },
        "drop_stage_counts_pos_55": {str(k): int(v) for k, v in trace_df["drop_stage"].value_counts().items()},
        "exploratory_lead_49_pos_missing": {
            "core_4": lead_missing,
            "all_12_pos": all_12_missing_pos,
            "all_12_neg": all_12_missing_neg,
        },
        "false_match_checks": {
            "pairs_checked": int(len(all_pairs)),
            "host_norm_mismatch": int(len(suspect_host)),
            "period_rel_diff_gt_5pct": int(len(suspect_period)),
            "rade_ratio_outside_0p5_2": int(len(suspect_rade)),
        },
    }
    (OUT_DIR / "matching_trace_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Markdown report
    dropped_6 = trace_df.loc[trace_df["drop_stage"] == "PHL_TO_NASA"]
    dropped_20 = trace_df.loc[trace_df["drop_stage"] == "MODEL_TO_MATCHED"]
    retained_29 = trace_df.loc[trace_df["drop_stage"] == "RETAINED"]

    lines = [
        "# S1-3 Matching Pipeline & Lost-Positives Trace Report",
        "",
        f"- **Generated (UTC):** {summary['created_at_utc']}",
        f"- **Git:** `{summary['git']['branch']}` @ `{summary['git']['commit_short']}` (dirty={summary['git']['dirty']})",
        "- **Command:** `.sr/bin/python research/audit/s1_3_matching_trace.py`",
        "",
        "## 1. Funnel Summary",
        "",
        "| Stage | Total rows | Positives (`p_habitable=1`) | Negatives (`0`) | Notes |",
        "|---|---:|---:|---:|---|",
        f"| Raw `PHL-EC.csv` | {funnel['phl_total']} | {funnel['phl_pos']} | {funnel['phl_neg']} | 2,906 hosts, 47 pos hosts |",
        f"| Normalized-name match in `NASA_exoplanet_dataset.csv` | {funnel['in_nasa_norm_total']} | {funnel['in_nasa_norm_pos']} | {funnel['in_nasa_norm_neg']} | Exact: {exact_matches}; norm-only: {len(extra_norm)} |",
        f"| `exoplanet_model_dataset.csv` | {funnel['in_model_csv_total']} | {funnel['in_model_csv_pos']} | {funnel['in_model_csv_neg']} | **No `pl_name` column** (reconciled {funnel['in_model_via_nasa_key_pos']}/49 pos via composite key) |",
        f"| `model_complete` (all 12 features non-null, dedup) | {funnel['model_complete_12_total']} | {funnel['model_complete_12_pos']} | {funnel['model_complete_12_total'] - funnel['model_complete_12_pos']} | Drops complete-case incomplete rows |",
        f"| `matched_data.csv` (inner merge w/ `tsm_complete`) | {funnel['matched_csv_total']} | {funnel['matched_csv_pos']} | {funnel['matched_csv_neg']} | Reconciled {funnel['in_matched_via_nasa_key_pos']}/29 pos via composite key |",
        "",
        f"- **Reconciliation check (55 = 49 + 6; 49 = 29 + 20):** `{summary['drop_stage_counts_pos_55']}`",
        f"- **Notebook inner-merge reproduction:** `repro_merge={len(repro_merge)}` rows (`pos={int(repro_merge['p_habitable'].sum())}`) vs `matched_data.csv={len(matched)}` rows (`pos={int(matched['p_habitable'].sum())}`).",
        f"- **Duplicates:** `phl_norm={dup_phl}`, `nasa_norm={dup_nasa}`, `tsm_norm={dup_tsm}`, `model_exact_rows={dup_model_rows}`, `model_match_cols={dup_model_keys}`, `matched_match_cols={dup_matched_keys}`.",
        "",
        "## 2. Six Positives Lost: `PHL-EC.csv` → `NASA_exoplanet_dataset.csv`",
        "",
        "| PHL Name | Host | Kepler Alias | KOI Alias | `P. Confirmed` | Method | Reason |",
        "|---|---|---|---|---:|---|---|",
    ]
    for _, r in dropped_6.iterrows():
        lines.append(
            f"| `{r['phl_name']}` | `{r['phl_host']}` | `{r['phl_kepler']}` | `{r['phl_koi']}` | "
            f"{r['phl_confirmed']} | {r['phl_disc_method']} | {r['drop_reason']} |"
        )
    lines.extend([
        "",
        f"- Alias rescue from PHL `P. Name Kepler` / `P. Name KOI`: pos Kepler={pos_kepler_rescue}, pos KOI={pos_koi_rescue}, neg Kepler={neg_kepler_rescue}, neg KOI={neg_koi_rescue}.",
        f"- Fuzzy/host candidate rows inspected in `missing_6_alias_candidates.csv`: **{len(fuzzy_df)}** rows.",
        "",
        "## 3. Twenty Positives Lost: `exoplanet_model_dataset.csv` → `matched_data.csv`",
        "",
        "| PHL Name | NASA `pl_name` | In TSM CSV | Missing count (of 12) | Missing features |",
        "|---|---|---|---:|---|",
    ])
    for _, r in dropped_20.iterrows():
        lines.append(
            f"| `{r['phl_name']}` | `{r['nasa_pl_name']}` | `{r['in_tsm_norm']}` | {r['n_missing_in_12']} | `{r['missing_features_12']}` |"
        )

    lines.extend([
        "",
        "## 4. Exploratory Lead Verification (49 Positives in `exoplanet_model_dataset.csv`)",
        "",
        "| Feature | Missing (of 49 pos) | Missing (of 3,416 neg) |",
        "|---|---:|---:|",
    ])
    for f in ENV_FEATURES:
        lines.append(f"| `{f}` | {all_12_missing_pos[f]} | {all_12_missing_neg[f]} |")

    core_all_present = all(v == 0 for v in lead_missing.values())
    lines.extend([
        "",
        f"- **Exploratory lead verdict:** All 49 positives have non-missing `pl_rade`, `pl_bmasse`, `pl_insol`, and `st_teff`? **`{core_all_present}`** (`{lead_missing}`).",
        "- Notice that dropping rows for `matched_data.csv` came **both** from incomplete 12-feature rows (e.g., `pl_orbeccen`, `st_age`, `st_lum`, `st_met`, `pl_eqt`) **and** from non-transiting / incomplete-TSM rows (`in_tsm_norm == False`).",
        "",
        "## 5. False-Match & Collision Audit",
        "",
        f"- Normalized pairs checked: **{len(all_pairs)}**",
        f"- Host-name normalized mismatch (`S. Name != hostname`): **{len(suspect_host)}** (`check_host_name_mismatch.csv`)",
        f"- Orbital period relative difference > 5%: **{len(suspect_period)}** (`check_period_mismatch_gt5pct.csv`)",
        f"- Radius ratio outside `[0.5, 2.0]`: **{len(suspect_rade)}** (`check_rade_ratio_outside_0p5_2.csv`)",
        f"- Retained positives verified in `matched_data.csv`: **{len(retained_29)}**.",
        "",
    ])
    (OUT_DIR / "matching_trace_report.md").write_text("\n".join(lines), encoding="utf-8")

    # Proposed alias-matching spec
    spec_lines = [
        "# Proposed Name-and-Alias Matching Specification (for Stage 2 `S2-1`)",
        "",
        "## Goals",
        "- Eliminate the undocumented composite float-value join (`hostname` + 12 features) and **always preserve `pl_name` and `phl_name`**.",
        "- Recover valid PHL planets whose canonical names differ from NASA `pscomppars` `pl_name` (punctuation, spaces, catalogue prefixes, `GJ`/`Gliese`, `Kepler`/`KOI`, `HD`/`HIP`).",
        "- Prevent silent false matches, many-to-one collisions, and unlogged drops.",
        "",
        "## Matching Hierarchy (strictly ordered; stop at first unambiguous 1:1 hit)",
        "1. **Tier 1 — Exact canonical name:** `PHL['P. Name'] == NASA['pl_name']`.",
        "2. **Tier 2 — Normalized name:** strip case, whitespace, hyphens, underscores, apostrophes (`re.sub(r'[\\s\\-_\']+', '', s.lower())`).",
        "3. **Tier 3 — Catalogue alias columns:** match normalized `PHL['P. Name Kepler']` and `PHL['P. Name KOI']` against normalized `NASA['pl_name']` (and NASA alias table if approved).",
        "4. **Tier 4 — Curated, human-approved alias table:** `research/config/planet_aliases.csv` with columns `phl_name, nasa_pl_name, evidence_source, verified_by` (e.g., `GJ` ↔ `Gliese`, `Proxima Cen` ↔ `Proxima Centauri`, `Kapteyn` ↔ `Kapteyn's` — **every entry explicitly cited and human-verified**).",
        "",
        "## Mandatory Safeguards & Validation",
        "1. **1:1 uniqueness:** Reject any normalized/alias key mapping to >1 row on either side (`validate='one_to_one'`). Log collisions and fail fast.",
        "2. **Physical sanity cross-check:** For every matched pair (all tiers), compute `period_rel_diff` and `rade_ratio`; flag pairs with `period_rel_diff > 0.05` or `rade_ratio` outside `[0.5, 2.0]` for manual review (never silently drop or accept).",
        "3. **Host-star consistency:** Check normalized host name match (allow curated host alias mapping, e.g., `GJ` ↔ `Gliese`).",
        "4. **Audit log output:** Every run writes `match_audit.csv` recording `phl_name, nasa_pl_name, match_tier, period_rel_diff, rade_ratio, host_match` plus `unmatched_phl.csv`.",
        "5. **Separate TSM attachment:** Attach `calculated_tsm` / `pl_tsm` with a **LEFT JOIN on `pl_name`** so non-transiting or TSM-missing planets are **never dropped** from the habitability-label benchmark!",
        "",
        "## Unit Tests Required (`research/tests/test_matching.py`)",
        "- Exact, case/hyphen/space normalization, Kepler/KOI alias, and curated alias tier precedence.",
        "- Duplicate key / collision rejection on both left and right sides.",
        "- Physical mismatch flagging (period > 5% diff, radius ratio outside [0.5, 2.0]).",
        "- Preservation of `pl_name`, `hostname`, and `p_habitable` with zero row loss on TSM left join.",
        "",
    ]
    (OUT_DIR / "alias_matching_spec.md").write_text("\n".join(spec_lines), encoding="utf-8")

    # Run metadata & log
    metadata = {
        "run_id": "s1_3_matching_trace",
        "task_id": "S1-3",
        "command": ".sr/bin/python research/audit/s1_3_matching_trace.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": summary["inputs_sha256"],
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-3 matching trace complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
