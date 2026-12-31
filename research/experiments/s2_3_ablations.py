"""S2-3: Feature-group ablations (including Earth Similarity post-label ablation).

Reuses exact 10x5x4 splits/seeds (101..110), estimators, grids, and statistical
tests from S2-2 (METHODOLOGY.md §4). Uses verbose=10 for live progress.
"""

from __future__ import annotations

import argparse
import os
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import StratifiedGroupKFold

from research.cv import (
    classification_metrics,
    holm_bonferroni,
    host_stratified_block_bootstrap_diff,
    nadeau_bengio_corrected_ttest,
    safe_inner_n_splits,
    verify_group_disjoint,
)
from research.dataset import (
    ENV_FEATURES,
    NO_MASS_11,
    NON_RULE_CONTEXT_3,
    PHL_CORE_7,
)
from research.experiments.s2_2_primary_cv import (
    DATASET_PATH,
    PARAM_GRIDS,
    build_estimator,
    model_raw_prob_and_logit,
)
from research.utils import BASE_DIR, write_run_manifest


ABLATION_SETS: dict[str, dict[str, Any]] = {
    "PHL-Core-7": {
        "features": PHL_CORE_7,
        "circularity_note": "Direct PHL-rule inputs only",
    },
    "Non-Rule-Context-3": {
        "features": NON_RULE_CONTEXT_3,
        "circularity_note": "External stellar context only (outside PHL rule)",
    },
    "No-Mass-11": {
        "features": NO_MASS_11,
        "circularity_note": "Env-12 excluding pl_bmasse and pl_dens",
    },
    "Env-12+TSM": {
        "features": ENV_FEATURES + ["calculated_tsm", "has_tsm"],
        "circularity_note": "Env-12 plus observability TSM & indicator",
    },
    "Env-12+PHL_ESI": {
        "features": ENV_FEATURES + ["p_esi", "p_int_esi", "p_surf_esi"],
        "circularity_note": "POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)",
    },
}


def _run_ablation_fold(
    ablation_name: str,
    features: list[str],
    rep_idx: int,
    seed: int,
    fold_idx: int,
    tr_idx: np.ndarray,
    te_idx: np.ndarray,
    df: pd.DataFrame,
    y: np.ndarray,
    groups: np.ndarray,
    grids: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], pd.DataFrame]:
    warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
    verify_group_disjoint(groups[tr_idx], groups[te_idx])
    X_all = df[features]
    X_tr, X_te = X_all.iloc[tr_idx], X_all.iloc[te_idx]
    y_tr, y_te = y[tr_idx], y[te_idx]
    g_tr = groups[tr_idx]

    k_in = safe_inner_n_splits(y_tr, g_tr, preferred=4)
    inner_cv = StratifiedGroupKFold(n_splits=k_in, shuffle=True, random_state=seed)
    inner_splits = list(inner_cv.split(X_tr, y_tr, g_tr))
    spw = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))

    local_rows: list[dict[str, Any]] = []
    pred_df = pd.DataFrame(
        {
            "ablation": ablation_name,
            "repeat": rep_idx,
            "seed": seed,
            "fold": fold_idx,
            "row_idx": te_idx,
            "pl_name": df["pl_name"].iloc[te_idx].to_numpy(),
            "group_id": groups[te_idx],
            "y_true": y_te,
        }
    )

    for m_name, param_list in grids.items():
        best_ap = -1.0
        best_params: dict[str, Any] = param_list[0]
        best_inner_logits = np.zeros(len(tr_idx), dtype=float)

        for params in param_list:
            oof_logits = np.zeros(len(tr_idx), dtype=float)
            oof_probs = np.zeros(len(tr_idx), dtype=float)
            for itr, ival in inner_splits:
                est = build_estimator(m_name, params, seed=seed, scale_pos_weight=spw)
                est.fit(X_tr.iloc[itr], y_tr[itr])
                p_val, l_val = model_raw_prob_and_logit(est, X_tr.iloc[ival])
                oof_probs[ival] = p_val
                oof_logits[ival] = l_val
            ap_in = float(average_precision_score(y_tr, oof_probs))
            if ap_in > best_ap:
                best_ap = ap_in
                best_params = params
                best_inner_logits = oof_logits

        calibrator = LogisticRegression(class_weight=None, max_iter=2000)
        calibrator.fit(best_inner_logits.reshape(-1, 1), y_tr)

        final_est = build_estimator(m_name, best_params, seed=seed, scale_pos_weight=spw)
        final_est.fit(X_tr, y_tr)
        p_te_raw, l_te = model_raw_prob_and_logit(final_est, X_te)
        p_te_cal = calibrator.predict_proba(l_te.reshape(-1, 1))[:, 1]

        pred_df[f"prob_raw_{m_name}"] = p_te_raw
        pred_df[f"prob_cal_{m_name}"] = p_te_cal

        m_ml = classification_metrics(y_te, p_te_raw, probs_cal=p_te_cal)
        local_rows.append(
            {
                "ablation": ablation_name,
                "repeat": rep_idx,
                "seed": seed,
                "fold": fold_idx,
                "n_train": len(tr_idx),
                "n_test": len(te_idx),
                "n_pos_test": int(y_te.sum()),
                "k_inner": k_in,
                "model": m_name,
                "best_params": str(best_params),
                **m_ml,
            }
        )
    return local_rows, pred_df


def run_ablations(
    df: pd.DataFrame,
    seeds: list[int],
    n_outer: int,
    n_boot: int,
    out_dir: Path,
    run_id: str,
    command: str,
    s2_2_dir: Path,
    smoke: bool = False,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    log(f"Starting {run_id}: ablations={list(ABLATION_SETS.keys())}, seeds={seeds}, n_outer={n_outer}")

    y = df["p_habitable"].to_numpy(dtype=int)
    groups = df["group_id"].to_numpy()
    grids = {k: v[:2] for k, v in PARAM_GRIDS.items()} if smoke else PARAM_GRIDS

    tasks = []
    for abl_name, abl_cfg in ABLATION_SETS.items():
        for rep_idx, seed in enumerate(seeds, start=1):
            outer_cv = StratifiedGroupKFold(n_splits=n_outer, shuffle=True, random_state=seed)
            for fold_idx, (tr_idx, te_idx) in enumerate(outer_cv.split(df, y, groups), start=1):
                tasks.append((abl_name, abl_cfg["features"], rep_idx, seed, fold_idx, tr_idx, te_idx))

    log(f"Dispatching {len(tasks)} total fold-ablation tasks with verbose=10...")
    results_list = Parallel(n_jobs=-1, verbose=10)(
        delayed(_run_ablation_fold)(
            abl_name, feats, rep_idx, seed, fold_idx, tr_idx, te_idx, df, y, groups, grids
        )
        for abl_name, feats, rep_idx, seed, fold_idx, tr_idx, te_idx in tasks
    )

    fold_rows: list[dict[str, Any]] = []
    pred_rows: list[pd.DataFrame] = []
    for l_rows, l_pred in results_list:
        fold_rows.extend(l_rows)
        pred_rows.append(l_pred)

    fold_df = pd.DataFrame(fold_rows)
    pred_df = pd.concat(pred_rows, ignore_index=True)
    fold_df.to_csv(out_dir / "ablation_fold_metrics.csv", index=False)
    pred_df.to_csv(out_dir / "ablation_oof_predictions.csv", index=False)

    # Load S2-2 reference (Env-12 + RuleA + RuleB)
    ref_folds = pd.read_csv(s2_2_dir / "fold_metrics.csv")
    ref_planets = pd.read_csv(s2_2_dir / "planet_mean_scores.csv")
    y_planet = ref_planets["y_true"].to_numpy(dtype=int)
    g_planet = ref_planets["group_id"].to_numpy()

    score_cols = [c for c in pred_df.columns if c.startswith(("prob_raw_", "prob_cal_"))]
    planet_df = (
        pred_df.groupby(["ablation", "row_idx", "pl_name", "group_id", "y_true"], as_index=False)[score_cols]
        .mean()
        .sort_values(["ablation", "row_idx"])
    )
    planet_df.to_csv(out_dir / "ablation_planet_mean_scores.csv", index=False)

    summary_rows = []
    stat_rows = []
    raw_pvals_ruleb = []
    raw_pvals_env12 = []

    n_tr_mean = float(fold_df["n_train"].mean())
    n_te_mean = float(fold_df["n_test"].mean())

    for abl_name, abl_cfg in ABLATION_SETS.items():
        p_sub = planet_df[planet_df["ablation"] == abl_name].sort_values("row_idx")
        for m_name in grids:
            f_sub = fold_df[(fold_df["ablation"] == abl_name) & (fold_df["model"] == m_name)].sort_values(["repeat", "fold"])
            pooled = classification_metrics(
                p_sub["y_true"].to_numpy(dtype=int),
                p_sub[f"prob_raw_{m_name}"].to_numpy(),
                probs_cal=p_sub[f"prob_cal_{m_name}"].to_numpy(),
            )
            summary_rows.append(
                {
                    "ablation": abl_name,
                    "circularity_note": abl_cfg["circularity_note"],
                    "n_features": len(abl_cfg["features"]),
                    "model": m_name,
                    "fold_ap_mean": float(f_sub["ap"].mean()),
                    "fold_ap_sd": float(f_sub["ap"].std(ddof=1)),
                    "pooled_ap": pooled["ap"],
                    "pooled_roc_auc": pooled["roc_auc"],
                    "pooled_p50": pooled["P@50"],
                    "pooled_r50": pooled["R@50"],
                    "pooled_brier_cal": pooled["brier_cal"],
                }
            )

            # Paired comparisons vs RuleB and vs S2-2 Env-12
            ref_rb = ref_folds[ref_folds["model"] == "PHL_RuleB_Snapshot"].sort_values(["repeat", "fold"])
            ref_env = ref_folds[ref_folds["model"] == m_name].sort_values(["repeat", "fold"])

            nb_rb = nadeau_bengio_corrected_ttest(f_sub["ap"].to_numpy() - ref_rb["ap"].to_numpy(), n_tr_mean, n_te_mean)
            nb_env = nadeau_bengio_corrected_ttest(f_sub["ap"].to_numpy() - ref_env["ap"].to_numpy(), n_tr_mean, n_te_mean)

            boot_rb = host_stratified_block_bootstrap_diff(
                y_planet, g_planet, p_sub[f"prob_raw_{m_name}"].to_numpy(), ref_planets["score_PHL_RuleB_Snapshot"].to_numpy(),
                n_boot=n_boot, seed=42,
            )
            boot_env = host_stratified_block_bootstrap_diff(
                y_planet, g_planet, p_sub[f"prob_raw_{m_name}"].to_numpy(), ref_planets[f"prob_raw_{m_name}"].to_numpy(),
                n_boot=n_boot, seed=42,
            )
            raw_pvals_ruleb.append(nb_rb["p_value_two_sided"])
            raw_pvals_env12.append(nb_env["p_value_two_sided"])
            stat_rows.append(
                {
                    "ablation": abl_name,
                    "model": m_name,
                    "pooled_delta_ap_vs_RuleB": boot_rb["delta_ap_obs"],
                    "ci95_low_vs_RuleB": boot_rb["ci_95_low"],
                    "ci95_high_vs_RuleB": boot_rb["ci_95_high"],
                    "nb_p_raw_vs_RuleB": nb_rb["p_value_two_sided"],
                    "pooled_delta_ap_vs_Env12": boot_env["delta_ap_obs"],
                    "ci95_low_vs_Env12": boot_env["ci_95_low"],
                    "ci95_high_vs_Env12": boot_env["ci_95_high"],
                    "nb_p_raw_vs_Env12": nb_env["p_value_two_sided"],
                }
            )

    holm_rb = holm_bonferroni(raw_pvals_ruleb)
    holm_env = holm_bonferroni(raw_pvals_env12)
    for row, h_rb, h_env in zip(stat_rows, holm_rb, holm_env):
        row["nb_p_holm_vs_RuleB"] = h_rb
        row["nb_p_holm_vs_Env12"] = h_env

    summary_df = pd.DataFrame(summary_rows)
    stats_df = pd.DataFrame(stat_rows)
    summary_df.to_csv(out_dir / "ablation_summary.csv", index=False)
    stats_df.to_csv(out_dir / "ablation_paired_tests.csv", index=False)

    rep_lines = [
        f"# {run_id} Feature-Group Ablation Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Command:** `{command}`",
        f"- **Reference `S2-2` dir:** `{s2_2_dir.relative_to(BASE_DIR)}`",
        "",
        "## Ablation Summary",
        "",
        summary_df.round(4).to_string(index=False),
        "",
        "## Paired Statistical Tests (vs `PHL_RuleB_Snapshot` and `S2-2 Env-12`)",
        "",
        stats_df.round(4).to_string(index=False),
        "",
    ]
    (out_dir / "ablation_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        out_dir,
        run_id=run_id,
        task_id="S2-3",
        command=command,
        config={"ablations": ABLATION_SETS, "n_outer": n_outer, "n_boot": n_boot, "smoke": smoke},
        seeds=seeds,
        input_paths=[DATASET_PATH, s2_2_dir / "fold_metrics.csv"],
    )
    log(f"{run_id} complete.")
    (out_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")

    parser = argparse.ArgumentParser(description="S2-3 Feature-Group Ablations")
    parser.add_argument("--smoke", action="store_true", help="Run fast smoke test against s2_2_smoke.")
    args = parser.parse_args()

    df = pd.read_csv(DATASET_PATH)
    if args.smoke:
        run_ablations(
            df=df,
            seeds=[101, 102],
            n_outer=5,
            n_boot=200,
            out_dir=BASE_DIR / "results" / "runs" / "s2_3_smoke",
            run_id="s2_3_smoke",
            command=".sr/bin/python -m research.experiments.s2_3_ablations --smoke",
            s2_2_dir=BASE_DIR / "results" / "runs" / "s2_2_smoke",
            smoke=True,
        )
    else:
        run_ablations(
            df=df,
            seeds=list(range(101, 111)),
            n_outer=5,
            n_boot=2000,
            out_dir=BASE_DIR / "results" / "runs" / "s2_3_ablations",
            run_id="s2_3_ablations",
            command=".sr/bin/python -m research.experiments.s2_3_ablations",
            s2_2_dir=BASE_DIR / "results" / "runs" / "s2_2_primary_cv",
            smoke=False,
        )


if __name__ == "__main__":
    main()
