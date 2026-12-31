"""Unit tests for published deterministic PHL habitability rules (boundary cases)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from research.phl_rule import PHLRuleConfig, evaluate_phl_rule, kopparapu_seff


def test_hz_edges_and_radius_mass_boundaries() -> None:
    teff = 5780.0
    s_in = float(kopparapu_seff(np.array([teff]), "recent_venus")[0])
    s_out = float(kopparapu_seff(np.array([teff]), "early_mars")[0])

    df = pd.DataFrame(
        [
            {"pl_name": "in_edge_pass", "st_teff": teff, "pl_insol": s_in, "pl_rade": 2.5, "pl_bmasse": 15.0},
            {"pl_name": "in_edge_fail", "st_teff": teff, "pl_insol": s_in + 1e-5, "pl_rade": 1.0, "pl_bmasse": 1.0},
            {"pl_name": "out_edge_pass", "st_teff": teff, "pl_insol": s_out, "pl_rade": 1.0, "pl_bmasse": 1.0},
            {"pl_name": "out_edge_fail", "st_teff": teff, "pl_insol": s_out - 1e-5, "pl_rade": 1.0, "pl_bmasse": 1.0},
            # Radius 2.6, Mass 10.0 -> passes Rule A (hwc_optimistic), fails Rule B (phl_ec_snapshot)
            {"pl_name": "mass_rescue", "st_teff": teff, "pl_insol": 1.0, "pl_rade": 2.6, "pl_bmasse": 10.0},
            # Radius 2.501, Mass 12.0 -> fails both
            {"pl_name": "too_big", "st_teff": teff, "pl_insol": 1.0, "pl_rade": 2.501, "pl_bmasse": 12.0},
        ]
    )

    res_a = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))
    assert res_a["rule_pass"].tolist() == [1, 0, 1, 0, 1, 0]

    res_b = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))
    assert res_b["rule_pass"].tolist() == [1, 0, 1, 0, 0, 0]


def test_teff_domain_and_missing_inputs_and_ranking() -> None:
    df = pd.DataFrame(
        [
            {"pl_name": "trappist_cool", "st_teff": 2550.0, "pl_insol": 0.66, "pl_rade": 0.92, "pl_bmasse": 0.64},
            {"pl_name": "missing_teff", "st_teff": np.nan, "pl_insol": 1.0, "pl_rade": 1.0, "pl_bmasse": 1.0},
            # Missing pl_insol but has st_lum=0.0 (1 L_sun) and pl_orbsmax=1.0 -> fallback S_p = 1.0
            {"pl_name": "flux_fallback", "st_teff": 5780.0, "pl_insol": np.nan, "st_lum": 0.0, "pl_orbsmax": 1.0, "pl_rade": 1.0, "pl_bmasse": 1.0},
        ]
    )

    res_a = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))
    assert bool(res_a.loc[0, "out_of_teff_domain"]) is True
    assert int(res_a.loc[0, "rule_pass"]) == 0  # strict domain fails
    assert bool(res_a.loc[1, "missing_rule_input"]) is True
    assert float(res_a.loc[1, "rule_score"]) == 0.0
    assert int(res_a.loc[2, "rule_pass"]) == 1
    assert float(res_a.loc[2, "rule_score"]) > float(res_a.loc[0, "rule_score"]) > float(res_a.loc[1, "rule_score"])

    res_b = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))
    assert int(res_b.loc[0, "rule_pass"]) == 1  # clamped Teff passes


def test_eccentric_mean_flux_adjustment() -> None:
    teff = 5780.0
    s_in = float(kopparapu_seff(np.array([teff]), "recent_venus")[0])
    # S_p = 0.95 * s_in passes circular, but with e=0.6 -> S_mean = S_p / 0.8 = 1.1875 * s_in > s_in -> fails
    df = pd.DataFrame(
        [{"pl_name": "ecc_planet", "st_teff": teff, "pl_insol": 0.95 * s_in, "pl_orbeccen": 0.6, "pl_rade": 1.0, "pl_bmasse": 1.0}]
    )
    res_circ = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic", use_eccentric_mean_flux=False))
    res_ecc = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic", use_eccentric_mean_flux=True))
    assert int(res_circ.loc[0, "rule_pass"]) == 1
    assert int(res_ecc.loc[0, "rule_pass"]) == 0
    assert math.isfinite(float(res_ecc.loc[0, "rule_score"]))
