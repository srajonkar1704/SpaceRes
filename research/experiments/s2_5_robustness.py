"""S2-5: Borderline, missing-value, and M=200 catalogue error-resampling robustness.

Implements frozen METHODOLOGY.md (§8):
1. Pre-defined borderline subset (flux within +-15% of HZ edges, R in [2,3] or M in [8,12], Teff outside [2600,7200]).
2. Missing-value subset (>=1 missing feature in Env-12 vs complete-case).
3. M=200 Monte Carlo error resampling (split-normal for asymmetric, Gaussian for symmetric,
   one-sided mirrored, missing held fixed in primary draw, flux-propagated pl_insol in secondary draw).
"""

from __future__ import annotations

import argparse
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from research.cv import safe_inner_n_splits, verify_group_disjoint
from research.dataset import ENV_FEATURES
from research.experiments.s2_2_primary_cv import (
    DATASET_PATH,
    build_estimator,
    model_raw_prob_and_logit,
)
from research.phl_rule import (
    TEFF_MAX_K,
    TEFF_MIN_K,
    PHLRuleConfig,
    compute_incident_flux,
    evaluate_phl_rule,
    kopparapu_seff,
)
from research.utils import BASE_DIR, write_run_manifest


S2_2_PLANET_SCORES = BASE_DIR / "results" / "runs" / "s2_2_primary_cv" / "planet_mean_scores.csv"

RESAMPLED_ERR_FEATURES = [
    "pl_rade",
    "pl_bmasse",
    "pl_dens",
    "pl_orbsmax",
    "pl_orbeccen",
    "st_teff",
    "st_lum",
    "st_met",
    "st_mass",
]

POSITIVE_CLAMP_FEATURES = {"pl_rade", "pl_bmasse", "pl_dens", "pl_orbsmax", "st_teff"}


def tag_borderline_and_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Apply frozen METHODOLOGY.md §8 borderline & missingness definitions."""
    teff = pd.to_numeric(df["st_teff"], errors="coerce").to_numpy(dtype=float)
    rade = pd.to_numeric(df["pl_rade"], errors="coerce").to_numpy(dtype=float)
    bmasse = pd.to_numeric(df["pl_bmasse"], errors="coerce").to_numpy(dtype=float)
    s_p = compute_incident_flux(df, use_eccentric_mean_flux=False)

    teff_clamped = np.clip(teff, TEFF_MIN_K, TEFF_MAX_K)
    s_in = kopparapu_seff(teff_clamped, "recent_venus")
    s_out = kopparapu_seff(teff_clamped, "early_mars")

    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_in = s_p / s_in
        ratio_out = s_p / s_out

    near_hz_edge = (
        (np.isfinite(ratio_in) & (ratio_in >= 0.85) & (ratio_in <= 1.15))
        | (np.isfinite(ratio_out) & (ratio_out >= 0.85) & (ratio_out <= 1.15))
    )
    near_size_edge = (
        (np.isfinite(rade) & (rade >= 2.0) & (rade <= 3.0))
        | (np.isfinite(bmasse) & (bmasse >= 8.0) & (bmasse <= 12.0))
    )
    teff_outside = np.isfinite(teff) & ((teff < TEFF_MIN_K) | (teff > TEFF_MAX_K))
    is_borderline = near_hz_edge | near_size_edge | teff_outside

    n_missing = df[ENV_FEATURES].isna().sum(axis=1).to_numpy(dtype=int)
    return pd.DataFrame(
        {
            "near_hz_edge": near_hz_edge,
            "near_size_edge": near_size_edge,
            "teff_outside": teff_outside,
            "is_borderline": is_borderline,
            "n_missing_env12": n_missing,
            "has_missing_env12": n_missing >= 1,
        },
        index=df.index,
    )


def evaluate_subsets(df: pd.DataFrame, scores_df: pd.DataFrame, tags: pd.DataFrame) -> pd.DataFrame:
    """Evaluate S2-2 pooled OOF scores & PHL rules on borderline vs non-borderline and missing vs complete."""
    merged = df[["pl_name", "p_habitable"]].merge(
        scores_df, on="pl_name", how="inner", validate="one_to_one"
    )
    assert len(merged) == len(df)
    y = merged["p_habitable"].to_numpy(dtype=int)

    score_cols = {
        "PHL_RuleA_HWC_Opt": merged["score_PHL_RuleA_HWC_Opt"].to_numpy(dtype=float),
        "PHL_RuleB_Snapshot": merged["score_PHL_RuleB_Snapshot"].to_numpy(dtype=float),
        "LR": merged["prob_raw_LR"].to_numpy(dtype=float),
        "RF": merged["prob_raw_RF"].to_numpy(dtype=float),
        "XGB": merged["prob_raw_XGB"].to_numpy(dtype=float),
    }

    subsets = {
        "All": np.ones(len(df), dtype=bool),
        "Borderline": tags["is_borderline"].to_numpy(),
        "Non-Borderline": ~tags["is_borderline"].to_numpy(),
        "Missing>=1": tags["has_missing_env12"].to_numpy(),
        "Complete-Case": ~tags["has_missing_env12"].to_numpy(),
    }

    rows = []
    for sub_name, mask in subsets.items():
        y_sub = y[mask]
        n_sub = int(mask.sum())
        n_pos = int(y_sub.sum())
        for m_name, s_arr in score_cols.items():
            s_sub = s_arr[mask]
            ap = float(average_precision_score(y_sub, s_sub)) if 0 < n_pos < n_sub else np.nan
            auc = float(roc_auc_score(y_sub, s_sub)) if 0 < n_pos < n_sub else np.nan
            rows.append(
                {
                    "subset": sub_name,
                    "n_rows": n_sub,
                    "n_pos": n_pos,
                    "model": m_name,
                    "ap": ap,
                    "roc_auc": auc,
                }
            )
    return pd.DataFrame(rows)


def _draw_perturbed_feature(
    val: np.ndarray,
    err1: np.ndarray,
    err2: np.ndarray,
    rng: np.random.Generator,
    feat: str,
) -> np.ndarray:
    """Draw one Monte Carlo sample handling symmetric, asymmetric, one-sided, and missing errors."""
    out = val.copy()
    has_val = np.isfinite(val)
    has_e1 = np.isfinite(err1)
    has_e2 = np.isfinite(err2)

    both = has_val & has_e1 & has_e2
    one_only = has_val & (has_e1 ^ has_e2)

    # Split-normal (exact symmetric when |err1| == |err2|)
    if both.any():
        u = rng.random(both.sum())
        z = np.abs(rng.standard_normal(both.sum()))
        e_pos = np.abs(err1[both])
        e_neg = np.abs(err2[both])
        delta = np.where(u < 0.5, -z * e_neg, z * e_pos)
        out[both] = val[both] + delta

    if one_only.any():
        sigma = np.where(has_e1[one_only], np.abs(err1[one_only]), np.abs(err2[one_only]))
        out[one_only] = val[one_only] + rng.standard_normal(one_only.sum()) * sigma

    if feat in POSITIVE_CLAMP_FEATURES:
        out = np.where(has_val, np.maximum(out, 1e-6), np.nan)
    elif feat == "pl_orbeccen":
        out = np.where(has_val, np.clip(out, 0.0, 0.9999), np.nan)
    return out


def _fit_oof_models(df: pd.DataFrame, seed: int = 101) -> tuple[dict[str, list[tuple[np.ndarray, Any, Any]]], dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Fit 5-fold out-of-fold LR/RF/XGB models on nominal data for leakage-free MC evaluation."""
    warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
    y = df["p_habitable"].to_numpy(dtype=int)
    groups = df["group_id"].to_numpy()
    X = df[ENV_FEATURES]
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)

    # Pre-selected representative hyperparameters (from S2-2 frozen grid) for fast MC scoring
    model_cfgs = {
        "LR": {"C": 1.0},
        "RF": {"n_estimators": 200, "max_depth": 8, "min_samples_leaf": 1},
        "XGB": {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1, "subsample": 0.8},
    }

    fold_models: dict[str, list[tuple[np.ndarray, Any, Any]]] = {m: [] for m in model_cfgs}
    nom_raw: dict[str, np.ndarray] = {m: np.zeros(len(df), dtype=float) for m in model_cfgs}
    nom_cal: dict[str, np.ndarray] = {m: np.zeros(len(df), dtype=float) for m in model_cfgs}

    for tr_idx, te_idx in cv.split(X, y, groups):
        verify_group_disjoint(groups[tr_idx], groups[te_idx])
        X_tr, X_te = X.iloc[tr_idx], X.iloc[te_idx]
        y_tr = y[tr_idx]
        g_tr = groups[tr_idx]
        spw = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))
        k_in = safe_inner_n_splits(y_tr, g_tr, preferred=4)
        inner_cv = StratifiedGroupKFold(n_splits=k_in, shuffle=True, random_state=seed)
        inner_splits = list(inner_cv.split(X_tr, y_tr, g_tr))

        for m_name, params in model_cfgs.items():
            in_logits = np.zeros(len(tr_idx), dtype=float)
            for itr, ival in inner_splits:
                est_in = build_estimator(m_name, params, seed=seed, scale_pos_weight=spw)
                est_in.fit(X_tr.iloc[itr], y_tr[itr])
                _, l_val = model_raw_prob_and_logit(est_in, X_tr.iloc[ival])
                in_logits[ival] = l_val

            cal = LogisticRegression(class_weight=None, max_iter=2000)
            cal.fit(in_logits.reshape(-1, 1), y_tr)

            est = build_estimator(m_name, params, seed=seed, scale_pos_weight=spw)
            est.fit(X_tr, y_tr)
            p_raw, l_te = model_raw_prob_and_logit(est, X_te)
            p_cal = cal.predict_proba(l_te.reshape(-1, 1))[:, 1]

            nom_raw[m_name][te_idx] = p_raw
            nom_cal[m_name][te_idx] = p_cal
            fold_models[m_name].append((te_idx, est, cal))

    return fold_models, nom_raw, nom_cal


def run_mc_resampling(
    df: pd.DataFrame,
    tags: pd.DataFrame,
    n_draws: int,
    propagate_flux: bool,
    fold_models: dict[str, list[tuple[np.ndarray, Any, Any]]],
    nom_raw: dict[str, np.ndarray],
    nom_cal: dict[str, np.ndarray],
    seed: int = 42,
) -> pd.DataFrame:
    """Run M Monte Carlo error-resampling draws across PHL rules and OOF ML models."""
    y = df["p_habitable"].to_numpy(dtype=int)
    is_pos = y == 1
    is_bord = tags["is_borderline"].to_numpy()

    # Nominal predictions
    nom_ra = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))
    nom_rb = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))

    nom_scores = {
        "PHL_RuleA_HWC_Opt": nom_ra["rule_score"].to_numpy(dtype=float),
        "PHL_RuleB_Snapshot": nom_rb["rule_score"].to_numpy(dtype=float),
        "LR": nom_raw["LR"],
        "RF": nom_raw["RF"],
        "XGB": nom_raw["XGB"],
    }
    nom_binary = {
        "PHL_RuleA_HWC_Opt": nom_ra["rule_pass"].to_numpy(dtype=int),
        "PHL_RuleB_Snapshot": nom_rb["rule_pass"].to_numpy(dtype=int),
        "LR": (nom_cal["LR"] >= 0.5).astype(int),
        "RF": (nom_cal["RF"] >= 0.5).astype(int),
        "XGB": (nom_cal["XGB"] >= 0.5).astype(int),
    }
    nom_top50 = {m: set(np.argsort(-s, kind="mergesort")[:50].tolist()) for m, s in nom_scores.items()}

    rng = np.random.default_rng(seed)
    err_arrays = {
        f: (
            pd.to_numeric(df[f], errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(df[f"{f}err1"], errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(df[f"{f}err2"], errors="coerce").to_numpy(dtype=float),
        )
        for f in RESAMPLED_ERR_FEATURES
    }

    ap_draws: dict[str, list[float]] = {m: [] for m in nom_scores}
    flip_all: dict[str, list[float]] = {m: [] for m in nom_scores}
    flip_pos: dict[str, list[float]] = {m: [] for m in nom_scores}
    flip_bord: dict[str, list[float]] = {m: [] for m in nom_scores}
    top50_jaccard: dict[str, list[float]] = {m: [] for m in nom_scores}

    for _ in range(n_draws):
        df_draw = df[ENV_FEATURES + ["pl_name"]].copy()
        for f, (v, e1, e2) in err_arrays.items():
            df_draw[f] = _draw_perturbed_feature(v, e1, e2, rng, f)

        if propagate_flux:
            lum = df_draw["st_lum"].to_numpy(dtype=float)
            a_au = df_draw["pl_orbsmax"].to_numpy(dtype=float)
            ecc = np.where(np.isfinite(df_draw["pl_orbeccen"]), df_draw["pl_orbeccen"].to_numpy(dtype=float), 0.0)
            ecc = np.clip(ecc, 0.0, 0.9999)
            valid = np.isfinite(lum) & np.isfinite(a_au) & (a_au > 0.0)
            new_insol = df_draw["pl_insol"].to_numpy(dtype=float).copy()
            new_insol[valid] = (10.0 ** lum[valid]) / ((a_au[valid] ** 2) * np.sqrt(1.0 - ecc[valid] ** 2))
            df_draw["pl_insol"] = new_insol

        ra_d = evaluate_phl_rule(df_draw, PHLRuleConfig(variant="hwc_optimistic"))
        rb_d = evaluate_phl_rule(df_draw, PHLRuleConfig(variant="phl_ec_snapshot"))

        draw_scores: dict[str, np.ndarray] = {
            "PHL_RuleA_HWC_Opt": ra_d["rule_score"].to_numpy(dtype=float),
            "PHL_RuleB_Snapshot": rb_d["rule_score"].to_numpy(dtype=float),
        }
        draw_binary: dict[str, np.ndarray] = {
            "PHL_RuleA_HWC_Opt": ra_d["rule_pass"].to_numpy(dtype=int),
            "PHL_RuleB_Snapshot": rb_d["rule_pass"].to_numpy(dtype=int),
        }

        X_draw = df_draw[ENV_FEATURES]
        for m_name, folds in fold_models.items():
            s_arr = np.zeros(len(df), dtype=float)
            c_arr = np.zeros(len(df), dtype=float)
            for te_idx, est, cal in folds:
                p_r, l_te = model_raw_prob_and_logit(est, X_draw.iloc[te_idx])
                s_arr[te_idx] = p_r
                c_arr[te_idx] = cal.predict_proba(l_te.reshape(-1, 1))[:, 1]
            draw_scores[m_name] = s_arr
            draw_binary[m_name] = (c_arr >= 0.5).astype(int)

        for m_name in nom_scores:
            ap_draws[m_name].append(float(average_precision_score(y, draw_scores[m_name])))
            flips = draw_binary[m_name] != nom_binary[m_name]
            flip_all[m_name].append(float(flips.mean()))
            flip_pos[m_name].append(float(flips[is_pos].mean()))
            flip_bord[m_name].append(float(flips[is_bord].mean()))
            d_top = set(np.argsort(-draw_scores[m_name], kind="mergesort")[:50].tolist())
            jacc = len(d_top & nom_top50[m_name]) / len(d_top | nom_top50[m_name])
            top50_jaccard[m_name].append(float(jacc))

    mode = "flux_propagated" if propagate_flux else "direct_errors_only"
    rows = []
    for m_name in nom_scores:
        rows.append(
            {
                "mode": mode,
                "model": m_name,
                "nominal_ap": float(average_precision_score(y, nom_scores[m_name])),
                "mc_ap_mean": float(np.mean(ap_draws[m_name])),
                "mc_ap_sd": float(np.std(ap_draws[m_name], ddof=1)),
                "flip_rate_all": float(np.mean(flip_all[m_name])),
                "flip_rate_pos": float(np.mean(flip_pos[m_name])),
                "flip_rate_borderline": float(np.mean(flip_bord[m_name])),
                "top50_jaccard_mean": float(np.mean(top50_jaccard[m_name])),
            }
        )
    return pd.DataFrame(rows)


def run_robustness(
    n_draws: int,
    out_dir: Path,
    run_id: str,
    command: str,
    smoke: bool = False,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    log(f"Starting {run_id}: n_draws={n_draws}")
    df = pd.read_csv(DATASET_PATH)
    scores_df = pd.read_csv(S2_2_PLANET_SCORES)
    tags = tag_borderline_and_missing(df)

    n_bord = int(tags["is_borderline"].sum())
    n_bord_pos = int(df.loc[tags["is_borderline"], "p_habitable"].sum())
    n_miss = int(tags["has_missing_env12"].sum())
    n_miss_pos = int(df.loc[tags["has_missing_env12"], "p_habitable"].sum())
    log(f"Borderline: {n_bord}/{len(df)} (pos={n_bord_pos}); Missing>=1: {n_miss}/{len(df)} (pos={n_miss_pos})")

    sub_df = evaluate_subsets(df, scores_df, tags)
    sub_df.to_csv(out_dir / "subset_performance.csv", index=False)

    fold_models, nom_raw, nom_cal = _fit_oof_models(df, seed=101)
    mc_direct = run_mc_resampling(df, tags, n_draws, False, fold_models, nom_raw, nom_cal, seed=42)
    mc_flux = run_mc_resampling(df, tags, n_draws, True, fold_models, nom_raw, nom_cal, seed=43)
    mc_df = pd.concat([mc_direct, mc_flux], ignore_index=True)
    mc_df.to_csv(out_dir / "mc_error_resampling.csv", index=False)

    rep_lines = [
        f"# {run_id} Borderline, Missing-Value & Error-Resampling Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Command:** `{command}`",
        f"- **Borderline planets:** {n_bord}/{len(df)} (`{n_bord_pos}` positives); **Missing >= 1 Env-12:** {n_miss}/{len(df)} (`{n_miss_pos}` positives).",
        f"- **Monte Carlo draws:** `M = {n_draws}` per mode (`direct_errors_only` and `flux_propagated`).",
        "",
        "## 1. Performance by Pre-Defined Subset (`S2-2` Pooled OOF)",
        "",
        sub_df.round(4).to_string(index=False),
        "",
        "## 2. Catalogue Error-Resampling Stability",
        "",
        mc_df.round(4).to_string(index=False),
        "",
    ]
    (out_dir / "robustness_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        out_dir,
        run_id=run_id,
        task_id="S2-5",
        command=command,
        config={"n_draws": n_draws, "resampled_features": RESAMPLED_ERR_FEATURES, "smoke": smoke},
        seeds=[42, 43, 101],
        input_paths=[DATASET_PATH, S2_2_PLANET_SCORES],
    )
    log(f"{run_id} complete.")
    (out_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="S2-5 Robustness & Error Resampling")
    parser.add_argument("--smoke", action="store_true", help="Run M=20 smoke test.")
    args = parser.parse_args()

    if args.smoke:
        run_robustness(
            n_draws=20,
            out_dir=BASE_DIR / "results" / "runs" / "s2_5_smoke",
            run_id="s2_5_smoke",
            command=".sr/bin/python -m research.experiments.s2_5_robustness --smoke",
            smoke=True,
        )
    else:
        run_robustness(
            n_draws=200,
            out_dir=BASE_DIR / "results" / "runs" / "s2_5_robustness",
            run_id="s2_5_robustness",
            command=".sr/bin/python -m research.experiments.s2_5_robustness",
            smoke=False,
        )


if __name__ == "__main__":
    main()
