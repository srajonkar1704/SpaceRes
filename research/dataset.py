"""Audited 4-tier 1:1 dataset builder for SpaceRes Stage 2.

Joins PHL-EC.csv labels onto ResDA/NASA_exoplanet_dataset.csv using strict
1:1 name-and-alias matching, preserves `pl_name`, `phl_name`, and `hostname`,
normalizes binary/multi-star `group_id`, and left-joins TSM without dropping
non-transiting planets or incomplete auxiliary rows.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from research.utils import BASE_DIR


PHL_RAW_PATH = BASE_DIR / "data" / "raw" / "PHL-EC.csv"
NASA_SNAPSHOT_PATH = BASE_DIR / "ResDA" / "NASA_exoplanet_dataset.csv"
TSM_VALIDATED_PATH = BASE_DIR / "data" / "processed" / "tsm_validated_candidates.csv"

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

PHL_CORE_7 = [
    "pl_rade",
    "pl_bmasse",
    "pl_insol",
    "st_teff",
    "st_lum",
    "pl_orbsmax",
    "pl_orbeccen",
]

NON_RULE_CONTEXT_3 = ["st_mass", "st_met", "st_age"]

NO_MASS_11 = [c for c in ENV_FEATURES if c not in ("pl_bmasse", "pl_dens")]

ERROR_COLUMNS = [
    "pl_bmasseerr1", "pl_bmasseerr2", "pl_bmasselim",
    "pl_radeerr1", "pl_radeerr2", "pl_radelim",
    "pl_denserr1", "pl_denserr2",
    "pl_orbper", "pl_orbpererr1", "pl_orbpererr2",
    "pl_orbsmaxerr1", "pl_orbsmaxerr2",
    "pl_orbeccenerr1", "pl_orbeccenerr2",
    "st_tefferr1", "st_tefferr2",
    "st_masserr1", "st_masserr2",
    "st_rad", "st_raderr1", "st_raderr2",
    "st_lumerr1", "st_lumerr2",
    "st_meterr1", "st_meterr2",
    "sy_dist", "sy_disterr1", "sy_disterr2",
]


def normalize_planet_name(val: object) -> str:
    """Normalize planet name by lowercasing and stripping whitespace, hyphens, underscores, apostrophes."""
    if pd.isna(val):
        return ""
    return re.sub(r"[\s\-_']+", "", str(val).strip().lower())


def normalize_group_id(host: object) -> str:
    """Normalize host-star identifier, collapsing binary/multi-star component suffixes (A/B/C/AB/BC)."""
    if pd.isna(host):
        return ""
    s = str(host).strip()
    s = re.sub(r"\s+(AB|BC|AC|[A-D])$", "", s)
    return re.sub(r"\s+", " ", s)


def _ensure_unique_keys(df: pd.DataFrame, key_col: str, side: str) -> None:
    non_empty = df.loc[df[key_col] != "", key_col]
    dups = non_empty[non_empty.duplicated(keep=False)]
    if not dups.empty:
        sample = dups.unique()[:5].tolist()
        raise ValueError(f"Duplicate non-empty {key_col} on {side} side: {sample}")


def match_phl_to_nasa(
    phl: pd.DataFrame,
    nasa: pd.DataFrame,
    aliases: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Perform 4-tier 1:1 matching from PHL to NASA, returning (matched_df, audit_df, unmatched_phl_df)."""
    phl = phl.copy()
    nasa = nasa.copy()

    phl["_phl_idx"] = phl.index
    phl["_norm"] = phl["P. Name"].map(normalize_planet_name)
    phl["_norm_kepler"] = (
        phl["P. Name Kepler"].map(normalize_planet_name) if "P. Name Kepler" in phl else ""
    )
    phl["_norm_koi"] = (
        phl["P. Name KOI"].map(normalize_planet_name) if "P. Name KOI" in phl else ""
    )
    nasa["_nasa_idx"] = nasa.index
    nasa["_norm"] = nasa["pl_name"].map(normalize_planet_name)

    _ensure_unique_keys(phl, "_norm", "PHL")
    _ensure_unique_keys(nasa, "_norm", "NASA")

    nasa_by_exact = nasa.set_index("pl_name", drop=False)
    nasa_by_norm = nasa.set_index("_norm", drop=False)

    alias_map: dict[str, str] = {}
    if aliases is not None and len(aliases) > 0:
        for _, ar in aliases.iterrows():
            alias_map[str(ar["phl_name"])] = str(ar["nasa_pl_name"])

    used_nasa: set[str] = set()
    match_records: list[dict[str, Any]] = []
    unmatched_rows: list[dict[str, Any]] = []

    for _, prow in phl.iterrows():
        p_name = str(prow["P. Name"])
        hit_nasa_name: str | None = None
        tier: str = ""

        # Tier 1: Exact canonical name
        if p_name in nasa_by_exact.index:
            hit_nasa_name = p_name
            tier = "tier1_exact"
        # Tier 2: Normalized name
        elif prow["_norm"] != "" and prow["_norm"] in nasa_by_norm.index:
            hit_nasa_name = str(nasa_by_norm.loc[prow["_norm"], "pl_name"])
            tier = "tier2_normalized"
        # Tier 3: PHL Kepler / KOI aliases
        elif prow["_norm_kepler"] != "" and prow["_norm_kepler"] in nasa_by_norm.index:
            hit_nasa_name = str(nasa_by_norm.loc[prow["_norm_kepler"], "pl_name"])
            tier = "tier3_kepler_alias"
        elif prow["_norm_koi"] != "" and prow["_norm_koi"] in nasa_by_norm.index:
            hit_nasa_name = str(nasa_by_norm.loc[prow["_norm_koi"], "pl_name"])
            tier = "tier3_koi_alias"
        # Tier 4: Curated alias table
        elif p_name in alias_map and alias_map[p_name] in nasa_by_exact.index:
            hit_nasa_name = alias_map[p_name]
            tier = "tier4_curated_alias"

        if hit_nasa_name is None:
            unmatched_rows.append(
                {
                    "phl_name": p_name,
                    "phl_host": prow.get("S. Name", ""),
                    "p_habitable": prow.get("P. Habitable", np.nan),
                    "p_confirmed": prow.get("P. Confirmed", np.nan),
                }
            )
            continue

        if hit_nasa_name in used_nasa:
            raise ValueError(f"Many-to-one collision: NASA planet '{hit_nasa_name}' matched multiple PHL rows.")
        used_nasa.add(hit_nasa_name)

        nrow = nasa_by_exact.loc[hit_nasa_name]
        p_per = pd.to_numeric(prow.get("P. Period (days)"), errors="coerce")
        n_per = pd.to_numeric(nrow.get("pl_orbper"), errors="coerce")
        period_rel_diff = (
            abs(float(n_per) - float(p_per)) / float(p_per)
            if pd.notna(p_per) and pd.notna(n_per) and float(p_per) > 0
            else np.nan
        )
        p_rad = pd.to_numeric(prow.get("P. Radius (EU)"), errors="coerce")
        n_rad = pd.to_numeric(nrow.get("pl_rade"), errors="coerce")
        rade_ratio = (
            float(n_rad) / float(p_rad)
            if pd.notna(p_rad) and pd.notna(n_rad) and float(p_rad) > 0
            else np.nan
        )
        host_match = normalize_planet_name(prow.get("S. Name", "")) == normalize_planet_name(nrow.get("hostname", ""))
        physical_flag = (
            (pd.notna(period_rel_diff) and period_rel_diff > 0.05)
            or (pd.notna(rade_ratio) and (rade_ratio < 0.5 or rade_ratio > 2.0))
        )

        match_records.append(
            {
                "phl_name": p_name,
                "nasa_pl_name": hit_nasa_name,
                "match_tier": tier,
                "phl_host": prow.get("S. Name", ""),
                "nasa_host": nrow.get("hostname", ""),
                "host_norm_match": bool(host_match),
                "period_rel_diff": period_rel_diff,
                "rade_ratio": rade_ratio,
                "physical_flag": bool(physical_flag),
                "p_habitable": int(prow["P. Habitable"]),
                "p_esi": pd.to_numeric(prow.get("P. ESI"), errors="coerce"),
                "p_int_esi": pd.to_numeric(prow.get("P. Int ESI"), errors="coerce"),
                "p_surf_esi": pd.to_numeric(prow.get("P. Surf ESI"), errors="coerce"),
                "phl_min_mass_eu": pd.to_numeric(prow.get("P. Min Mass (EU)"), errors="coerce"),
            }
        )

    audit_df = pd.DataFrame(match_records)
    unmatched_df = pd.DataFrame(unmatched_rows)

    merged = audit_df[
        ["phl_name", "nasa_pl_name", "match_tier", "p_habitable", "p_esi", "p_int_esi", "p_surf_esi", "phl_min_mass_eu"]
    ].merge(
        nasa.drop(columns=["_nasa_idx", "_norm"], errors="ignore"),
        left_on="nasa_pl_name",
        right_on="pl_name",
        how="inner",
        validate="one_to_one",
    )
    merged["group_id"] = merged["hostname"].map(normalize_group_id)
    return merged, audit_df, unmatched_df


def build_audited_dataset(
    phl_path: Path = PHL_RAW_PATH,
    nasa_path: Path = NASA_SNAPSHOT_PATH,
    tsm_path: Path = TSM_VALIDATED_PATH,
    aliases_path: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build the Stage 2 audited modelling dataset with left-joined TSM."""
    phl = pd.read_csv(phl_path, low_memory=False)
    nasa = pd.read_csv(nasa_path, low_memory=False)
    tsm = pd.read_csv(tsm_path, low_memory=False)
    aliases = pd.read_csv(aliases_path) if aliases_path and aliases_path.exists() else None

    merged, audit_df, unmatched_df = match_phl_to_nasa(phl, nasa, aliases=aliases)

    # Left-join TSM on exact pl_name so non-transiting or incomplete rows are NEVER dropped
    tsm_cols = ["pl_name", "tran_flag", "pl_tsm", "calculated_tsm", "calculated_tsm_rounded"]
    tsm_sub = tsm[[c for c in tsm_cols if c in tsm.columns]].drop_duplicates(subset=["pl_name"])
    merged = merged.merge(tsm_sub, on="pl_name", how="left", validate="one_to_one")
    merged["has_tsm"] = merged["calculated_tsm"].notna().astype(int)
    return merged, audit_df, unmatched_df
