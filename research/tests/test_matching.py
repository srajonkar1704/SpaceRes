"""Unit tests for 4-tier matching, collision rejection, physical checks, and TSM left join."""

from __future__ import annotations

import pandas as pd
import pytest

from research.dataset import match_phl_to_nasa, normalize_group_id, normalize_planet_name


def test_normalization_and_group_id() -> None:
    assert normalize_planet_name("TRAPPIST-1 e") == "trappist1e"
    assert normalize_planet_name("  Kepler_62-e' ") == "kepler62e"
    assert normalize_group_id("WASP-94 A") == "WASP-94"
    assert normalize_group_id("WASP-94 B") == "WASP-94"
    assert normalize_group_id("GJ 667 C") == "GJ 667"
    assert normalize_group_id("Kepler-186") == "Kepler-186"


def test_four_tier_precedence_and_physical_flag() -> None:
    phl = pd.DataFrame(
        [
            {"P. Name": "Planet A b", "P. Name Kepler": "", "P. Name KOI": "", "S. Name": "Planet A", "P. Habitable": 1, "P. Period (days)": 10.0, "P. Radius (EU)": 1.2},
            {"P. Name": "Planet-B b", "P. Name Kepler": "", "P. Name KOI": "", "S. Name": "Planet-B", "P. Habitable": 0, "P. Period (days)": 20.0, "P. Radius (EU)": 2.0},
            {"P. Name": "KOI-999.01", "P. Name Kepler": "Kepler-999 b", "P. Name KOI": "", "S. Name": "KOI-999", "P. Habitable": 1, "P. Period (days)": 30.0, "P. Radius (EU)": 1.5},
            {"P. Name": "Alias X b", "P. Name Kepler": "", "P. Name KOI": "", "S. Name": "Alias X", "P. Habitable": 0, "P. Period (days)": 100.0, "P. Radius (EU)": 1.0},
            {"P. Name": "Missing Z b", "P. Name Kepler": "", "P. Name KOI": "", "S. Name": "Missing Z", "P. Habitable": 0, "P. Period (days)": 5.0, "P. Radius (EU)": 1.0},
        ]
    )
    nasa = pd.DataFrame(
        [
            {"pl_name": "Planet A b", "hostname": "Planet A", "pl_orbper": 10.0, "pl_rade": 1.2},
            {"pl_name": "Planet B b", "hostname": "Planet B", "pl_orbper": 20.0, "pl_rade": 2.0},
            {"pl_name": "Kepler-999 b", "hostname": "Kepler-999", "pl_orbper": 30.0, "pl_rade": 1.5},
            # Period differs by > 5% -> physical_flag must trigger
            {"pl_name": "Target X b", "hostname": "Target X", "pl_orbper": 120.0, "pl_rade": 1.0},
        ]
    )
    aliases = pd.DataFrame([{"phl_name": "Alias X b", "nasa_pl_name": "Target X b"}])

    merged, audit, unmatched = match_phl_to_nasa(phl, nasa, aliases=aliases)
    assert len(merged) == 4
    assert len(unmatched) == 1
    assert unmatched.iloc[0]["phl_name"] == "Missing Z b"

    tiers = dict(zip(audit["phl_name"], audit["match_tier"]))
    assert tiers == {
        "Planet A b": "tier1_exact",
        "Planet-B b": "tier2_normalized",
        "KOI-999.01": "tier3_kepler_alias",
        "Alias X b": "tier4_curated_alias",
    }
    flags = dict(zip(audit["phl_name"], audit["physical_flag"]))
    assert flags["Alias X b"] is True
    assert flags["Planet A b"] is False


def test_duplicate_key_collision_rejected() -> None:
    phl = pd.DataFrame(
        [
            {"P. Name": "Star-1 b", "S. Name": "Star-1", "P. Habitable": 0},
            {"P. Name": "Star 1 b", "S. Name": "Star 1", "P. Habitable": 0},
        ]
    )
    nasa = pd.DataFrame([{"pl_name": "Star 1 b", "hostname": "Star 1"}])
    with pytest.raises(ValueError, match="Duplicate"):
        match_phl_to_nasa(phl, nasa)
