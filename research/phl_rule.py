"""Published deterministic PHL habitability rule(s) (S1-7 reference implementation).

Primary sources:
- PHL Habitable Worlds Catalog (HWC): https://phl.upr.edu/hwc
- Kopparapu et al. (2013), ApJ 765, 131 (DOI: 10.1088/0004-637X/765/2/131)
- Kopparapu et al. (2013) Erratum, ApJ 770, 82 (DOI: 10.1088/0004-637X/770/1/82)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd


TEFF_MIN_K = 2600.0
TEFF_MAX_K = 7200.0

# Kopparapu et al. (2013) Erratum, ApJ 770, 82 coefficients
KOPPARAPU_2013_ERRATUM = {
    "recent_venus": (1.7763, 1.4336e-4, 3.3954e-8, -7.6364e-12, -1.1950e-15),
    "runaway_greenhouse": (1.0385, 1.2456e-4, 1.4612e-8, -7.6345e-12, -1.7511e-15),
    "moist_greenhouse": (1.0140, 8.1774e-5, 1.7063e-8, -4.3241e-12, -6.6462e-16),
    "maximum_greenhouse": (0.3507, 5.9578e-5, 1.6707e-9, -3.0058e-12, -5.1925e-16),
    "early_mars": (0.3207, 5.5496e-5, 1.2828e-9, -2.8558e-12, -4.7359e-16),
}


@dataclass(frozen=True)
class PHLRuleConfig:
    """Configuration for deterministic PHL habitability rule evaluation."""

    variant: Literal["hwc_optimistic", "phl_ec_snapshot", "hwc_conservative"] = "hwc_optimistic"
    use_eccentric_mean_flux: bool = False


def kopparapu_seff(teff: np.ndarray, boundary: str) -> np.ndarray:
    """Compute Kopparapu et al. (2013 Erratum) effective stellar flux boundary."""
    s_sun, a, b, c, d = KOPPARAPU_2013_ERRATUM[boundary]
    t_star = np.asarray(teff, dtype=float) - 5780.0
    return s_sun + a * t_star + b * (t_star**2) + c * (t_star**3) + d * (t_star**4)


def compute_incident_flux(df: pd.DataFrame, use_eccentric_mean_flux: bool = False) -> np.ndarray:
    """Return incident stellar flux S_p (Earth units) with st_lum/orbsmax fallback."""
    s_p = pd.to_numeric(df["pl_insol"], errors="coerce").to_numpy(dtype=float) if "pl_insol" in df else np.full(len(df), np.nan)
    need_fallback = np.isnan(s_p) | (s_p <= 0.0)

    if need_fallback.any() and {"st_lum", "pl_orbsmax"}.issubset(df.columns):
        st_lum = pd.to_numeric(df["st_lum"], errors="coerce").to_numpy(dtype=float)
        a_au = pd.to_numeric(df["pl_orbsmax"], errors="coerce").to_numpy(dtype=float)
        valid_fb = need_fallback & np.isfinite(st_lum) & np.isfinite(a_au) & (a_au > 0.0)
        s_p[valid_fb] = (10.0 ** st_lum[valid_fb]) / (a_au[valid_fb] ** 2)

    if use_eccentric_mean_flux and "pl_orbeccen" in df.columns:
        ecc = pd.to_numeric(df["pl_orbeccen"], errors="coerce").to_numpy(dtype=float)
        valid_e = np.isfinite(ecc) & (ecc >= 0.0) & (ecc < 1.0) & np.isfinite(s_p) & (s_p > 0.0)
        s_p[valid_e] = s_p[valid_e] / np.sqrt(1.0 - ecc[valid_e] ** 2)

    return s_p


def evaluate_phl_rule(df: pd.DataFrame, config: PHLRuleConfig | None = None) -> pd.DataFrame:
    """Evaluate deterministic PHL rule on a dataframe without mutating input.

    Returns a DataFrame with:
    - rule_pass (int 0/1)
    - rule_score (float in [0, 1], higher = stronger candidate; missing inputs = 0.0)
    - in_hz (bool)
    - size_ok (bool)
    - out_of_teff_domain (bool)
    - missing_rule_input (bool)
    """
    cfg = config or PHLRuleConfig()
    n = len(df)
    teff = pd.to_numeric(df["st_teff"], errors="coerce").to_numpy(dtype=float)
    rade = pd.to_numeric(df["pl_rade"], errors="coerce").to_numpy(dtype=float) if "pl_rade" in df else np.full(n, np.nan)
    bmasse = pd.to_numeric(df["pl_bmasse"], errors="coerce").to_numpy(dtype=float) if "pl_bmasse" in df else np.full(n, np.nan)
    s_p = compute_incident_flux(df, use_eccentric_mean_flux=cfg.use_eccentric_mean_flux)

    out_of_teff = np.isfinite(teff) & ((teff < TEFF_MIN_K) | (teff > TEFF_MAX_K))
    teff_eval = np.clip(teff, TEFF_MIN_K, TEFF_MAX_K) if cfg.variant == "phl_ec_snapshot" else teff

    if cfg.variant == "hwc_conservative":
        inner_b, outer_b = "runaway_greenhouse", "maximum_greenhouse"
        r_lim, m_lim = 1.6, 3.0
    else:
        inner_b, outer_b = "recent_venus", "early_mars"
        r_lim, m_lim = 2.5, 10.0

    s_inner = kopparapu_seff(teff_eval, inner_b)
    s_outer = kopparapu_seff(teff_eval, outer_b)

    if cfg.variant == "phl_ec_snapshot":
        size_ok = np.isfinite(rade) & (rade <= r_lim)
        has_size_input = np.isfinite(rade)
        teff_ok = np.isfinite(teff)
    else:
        size_ok = (np.isfinite(rade) & (rade <= r_lim)) | (np.isfinite(bmasse) & (bmasse <= m_lim))
        has_size_input = np.isfinite(rade) | np.isfinite(bmasse)
        teff_ok = np.isfinite(teff) & ~out_of_teff

    missing_input = (~np.isfinite(teff)) | (~np.isfinite(s_p)) | (s_p <= 0.0) | (~has_size_input)
    in_hz = (~missing_input) & teff_ok & (s_p >= s_outer) & (s_p <= s_inner)
    rule_pass = (in_hz & size_ok).astype(int)

    # Continuous deterministic score for AP / Top-K ranking
    score = np.zeros(n, dtype=float)
    eval_mask = ~missing_input & np.isfinite(s_inner) & np.isfinite(s_outer) & (s_inner > 0) & (s_outer > 0)
    log_mid = np.zeros(n, dtype=float)
    log_mid[eval_mask] = 0.5 * (np.log10(s_inner[eval_mask]) + np.log10(s_outer[eval_mask]))
    delta_hz = np.zeros(n, dtype=float)
    delta_hz[eval_mask] = np.abs(np.log10(s_p[eval_mask]) - log_mid[eval_mask])

    pass_mask = eval_mask & (rule_pass == 1)
    fail_mask = eval_mask & (rule_pass == 0)
    score[pass_mask] = 0.5 + 0.5 / (1.0 + delta_hz[pass_mask])
    score[fail_mask] = 0.5 / (1.0 + delta_hz[fail_mask])

    return pd.DataFrame(
        {
            "rule_pass": rule_pass,
            "rule_score": score,
            "in_hz": in_hz,
            "size_ok": size_ok,
            "out_of_teff_domain": out_of_teff,
            "missing_rule_input": missing_input,
        },
        index=df.index,
    )
