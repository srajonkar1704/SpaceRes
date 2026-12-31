"""S2-2: Primary benchmark — deterministic PHL rules vs LR, Random Forest, XGBoost.

Implements frozen METHODOLOGY.md (§4-§6):
- Host-star grouped (group_id), repeated nested CV (10 repeats x 5 outer folds x 4 inner folds).
- Strict fold isolation for imputation, scaling, tuning (inner OOF AP), and sigmoid calibration.
- Nadeau & Bengio (2003) corrected resampled t-test + Holm-Bonferroni + host block bootstrap CIs.
- Pre-registered decision rule classification.
"""

from __future__ import annotations

import argparse
import itertools
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from research.cv import (
    classification_metrics,
    holm_bonferroni,
    host_stratified_block_bootstrap_diff,
    nadeau_bengio_corrected_ttest,
    safe_inner_n_splits,
    verify_group_disjoint,
)
from research.dataset import ENV_FEATURES
from research.phl_rule import PHLRuleConfig, evaluate_phl_rule
from research.utils import BASE_DIR, write_run_manifest


DATASET_PATH = BASE_DIR / "results" / "runs" / "s2_1_dataset_build" / "audited_dataset.csv"

PARAM_GRIDS: dict[str, list[dict[str, Any]]] = {
    "LR": [{"C": c} for c in (0.01, 0.1, 1.0, 10.0, 100.0)],
    "RF": [
        {"n_estimators": n, "max_depth": d, "min_samples_leaf": m}
        for n, d, m in itertools.product((200, 500), (4, 8, None), (1, 3, 5))
    ],
    "XGB": [
        {"n_estimators": n, "max_depth": d, "learning_rate": lr, "subsample": ss}
        for n, d, lr, ss in itertools.product((100, 300), (2, 4), (0.03, 0.1), (0.8, 1.0))
    ],
}


def build_estimator(model_name: str, params: dict[str, Any], seed: int, scale_pos_weight: float) -> Pipeline:
    if model_name == "LR":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(max_iter=3000, class_weight="balanced", solver="lbfgs", C=params["C"], random_state=seed)),
            ]
        )
    if model_name == "RF":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=params["n_estimators"],
                        max_depth=params["max_depth"],
                        min_samples_leaf=params["min_samples_leaf"],
                        class_weight="balanced_subsample",
                        n_jobs=1,
                        random_state=seed,
                    ),
                ),
            ]
        )
    if model_name == "XGB":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    XGBClassifier(
                        n_estimators=params["n_estimators"],
                        max_depth=params["max_depth"],
                        learning_rate=params["learning_rate"],
                        subsample=params["subsample"],
                        scale_pos_weight=scale_pos_weight,
                        eval_metric="logloss",
                        tree_method="hist",
                        n_jobs=1,
                        random_state=seed,
                    ),
                ),
            ]
        )
    raise ValueError(f"Unknown model: {model_name}")


def model_raw_prob_and_logit(pipe: Pipeline, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    probs = np.asarray(pipe.predict_proba(X)[:, 1], dtype=float)
    if hasattr(pipe.named_steps["classifier"], "decision_function"):
        logits = np.asarray(pipe.decision_function(X), dtype=float)
    else:
        p_clip = np.clip(probs, 1e-6, 1.0 - 1e-6)
        logits = np.log(p_clip / (1.0 - p_clip))
    return probs, logits


def _run_one_fold(
    rep_idx: int,
    seed: int,
    fold_idx: int,
    tr_idx: np.ndarray,
    te_idx: np.ndarray,
    X_all: pd.DataFrame,
    y: np.ndarray,
    groups: np.ndarray,
    pl_names: np.ndarray,
    rule_scores: dict[str, np.ndarray],
    grids: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], pd.DataFrame]:
    warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
    verify_group_disjoint(groups[tr_idx], groups[te_idx])
    X_tr, X_te = X_all.iloc[tr_idx], X_all.iloc[te_idx]
    y_tr, y_te = y[tr_idx], y[te_idx]
    g_tr = groups[tr_idx]

    k_in = safe_inner_n_splits(y_tr, g_tr, preferred=4)
    inner_cv = StratifiedGroupKFold(n_splits=k_in, shuffle=True, random_state=seed)
    inner_splits = list(inner_cv.split(X_tr, y_tr, g_tr))
    spw = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))

    local_fold_rows: list[dict[str, Any]] = []
    fold_pred_df = pd.DataFrame(
        {
            "repeat": rep_idx,
            "seed": seed,
            "fold": fold_idx,
            "row_idx": te_idx,
            "pl_name": pl_names[te_idx],
            "group_id": groups[te_idx],
            "y_true": y_te,
        }
    )
    for r_name, r_arr in rule_scores.items():
        r_te = r_arr[te_idx]
        fold_pred_df[f"score_{r_name}"] = r_te
        m_rule = classification_metrics(y_te, r_te)
        local_fold_rows.append(
            {
                "repeat": rep_idx,
                "seed": seed,
                "fold": fold_idx,
                "n_train": len(tr_idx),
                "n_test": len(te_idx),
                "n_pos_test": int(y_te.sum()),
                "k_inner": k_in,
                "model": r_name,
                "best_params": "fixed_published",
                **m_rule,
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

        fold_pred_df[f"prob_raw_{m_name}"] = p_te_raw
        fold_pred_df[f"prob_cal_{m_name}"] = p_te_cal

        m_ml = classification_metrics(y_te, p_te_raw, probs_cal=p_te_cal)
        local_fold_rows.append(
            {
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
    return local_fold_rows, fold_pred_df


def run_benchmark(
    df: pd.DataFrame,
    features: list[str],
    seeds: list[int],
    n_outer: int,
    n_boot: int,
    out_dir: Path,
    run_id: str,
    task_id: str,
    command: str,
    smoke: bool = False,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log(f"Starting {run_id}: N={len(df)}, pos={int(df['p_habitable'].sum())}, seeds={seeds}, n_outer={n_outer}")

    y = df["p_habitable"].to_numpy(dtype=int)
    groups = df["group_id"].to_numpy()
    X_all = df[features]

    # Deterministic PHL rules (independent of training folds)
    rule_a = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))
    rule_b = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))
    rule_cons = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_conservative"))
    rule_ecc = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic", use_eccentric_mean_flux=True))

    rule_scores = {
        "PHL_RuleA_HWC_Opt": rule_a["rule_score"].to_numpy(dtype=float),
        "PHL_RuleB_Snapshot": rule_b["rule_score"].to_numpy(dtype=float),
        "PHL_Rule_Cons": rule_cons["rule_score"].to_numpy(dtype=float),
        "PHL_RuleA_Ecc": rule_ecc["rule_score"].to_numpy(dtype=float),
    }

    grids = (
        {k: v[:2] for k, v in PARAM_GRIDS.items()} if smoke else PARAM_GRIDS
    )

    fold_tasks = []
    for rep_idx, seed in enumerate(seeds, start=1):
        outer_cv = StratifiedGroupKFold(n_splits=n_outer, shuffle=True, random_state=seed)
        for fold_idx, (tr_idx, te_idx) in enumerate(outer_cv.split(X_all, y, groups), start=1):
            fold_tasks.append((rep_idx, seed, fold_idx, tr_idx, te_idx))

    pl_names = df["pl_name"].to_numpy()
    results_list = Parallel(n_jobs=-1)(
        delayed(_run_one_fold)(
            rep_idx, seed, fold_idx, tr_idx, te_idx,
            X_all, y, groups, pl_names, rule_scores, grids,
        )
        for rep_idx, seed, fold_idx, tr_idx, te_idx in fold_tasks
    )
    fold_rows = []
    pred_rows = []
    for l_rows, l_pred in results_list:
        fold_rows.extend(l_rows)
        pred_rows.append(l_pred)
    log(f"Completed all {len(fold_tasks)} outer folds across {len(seeds)} repeats.")

    fold_df = pd.DataFrame(fold_rows)
    pred_df = pd.concat(pred_rows, ignore_index=True)
    fold_df.to_csv(out_dir / "fold_metrics.csv", index=False)
    pred_df.to_csv(out_dir / "oof_predictions.csv", index=False)

    # Repeat-averaged per-planet OOF scores
    score_cols = [c for c in pred_df.columns if c.startswith(("score_", "prob_raw_", "prob_cal_"))]
    planet_df = (
        pred_df.groupby(["row_idx", "pl_name", "group_id", "y_true"], as_index=False)[score_cols]
        .mean()
        .sort_values("row_idx")
    )
    planet_df.to_csv(out_dir / "planet_mean_scores.csv", index=False)

    # Model summary across folds + pooled repeat-averaged OOF
    summary_rows = []
    y_planet = planet_df["y_true"].to_numpy(dtype=int)
    g_planet = planet_df["group_id"].to_numpy()
    all_neg_brier = float(brier_score_loss(y_planet, np.zeros(len(y_planet))))

    for model_name in list(rule_scores.keys()) + list(grids.keys()):
        sub = fold_df[fold_df["model"] == model_name]
        if model_name in rule_scores:
            pooled = classification_metrics(y_planet, planet_df[f"score_{model_name}"].to_numpy())
        else:
            pooled = classification_metrics(
                y_planet,
                planet_df[f"prob_raw_{model_name}"].to_numpy(),
                probs_cal=planet_df[f"prob_cal_{model_name}"].to_numpy(),
            )
        summary_rows.append(
            {
                "model": model_name,
                "fold_ap_mean": float(sub["ap"].mean()),
                "fold_ap_sd": float(sub["ap"].std(ddof=1)),
                "fold_r50_mean": float(sub["R@50"].mean()),
                "pooled_ap": pooled["ap"],
                "pooled_roc_auc": pooled["roc_auc"],
                "pooled_p50": pooled["P@50"],
                "pooled_r50": pooled["R@50"],
                "pooled_brier_cal": pooled.get("brier_cal", pooled["brier_raw"]),
                "pooled_log_loss_cal": pooled.get("log_loss_cal", np.nan),
                "pooled_ece_cal": pooled.get("ece_cal", np.nan),
                "all_neg_brier": all_neg_brier,
            }
        )
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(out_dir / "model_summary.csv", index=False)

    # 6 Primary paired comparisons: (LR, RF, XGB) x (Rule A, Rule B)
    n_tr_mean = float(fold_df["n_train"].mean())
    n_te_mean = float(fold_df["n_test"].mean())
    stat_rows = []
    raw_pvals = []
    for m_name in grids:
        sub_m = fold_df[fold_df["model"] == m_name].sort_values(["repeat", "fold"])
        for r_name in ("PHL_RuleA_HWC_Opt", "PHL_RuleB_Snapshot"):
            sub_r = fold_df[fold_df["model"] == r_name].sort_values(["repeat", "fold"])
            diffs = sub_m["ap"].to_numpy() - sub_r["ap"].to_numpy()
            nb = nadeau_bengio_corrected_ttest(diffs, n_train=n_tr_mean, n_test=n_te_mean)
            boot = host_stratified_block_bootstrap_diff(
                y_planet,
                g_planet,
                planet_df[f"prob_raw_{m_name}"].to_numpy(),
                planet_df[f"score_{r_name}"].to_numpy(),
                n_boot=n_boot,
                seed=42,
            )
            r50_diff = float(sub_m["R@50"].mean() - sub_r["R@50"].mean())
            raw_pvals.append(nb["p_value_two_sided"])
            stat_rows.append(
                {
                    "ml_model": m_name,
                    "phl_rule": r_name,
                    "fold_delta_ap_mean": nb["mean_diff"],
                    "fold_delta_r50_mean": r50_diff,
                    "nb_t_stat": nb["t_stat"],
                    "nb_p_raw": nb["p_value_two_sided"],
                    "pooled_delta_ap": boot["delta_ap_obs"],
                    "boot_ci_95_low": boot["ci_95_low"],
                    "boot_ci_95_high": boot["ci_95_high"],
                }
            )

    holm_p = holm_bonferroni(raw_pvals)
    for row, hp in zip(stat_rows, holm_p):
        row["nb_p_holm"] = hp
    stats_df = pd.DataFrame(stat_rows)
    stats_df.to_csv(out_dir / "paired_statistical_tests.csv", index=False)

    # Pre-registered decision rule evaluation
    adds_something_models = []
    for m_name in grids:
        sub_s = stats_df[stats_df["ml_model"] == m_name]
        beats_both = (
            (sub_s["nb_p_holm"] < 0.05).all()
            and (sub_s["boot_ci_95_low"] > 0.0).all()
            and (
                (sub_s["pooled_delta_ap"] >= 0.03).all()
                or (sub_s["fold_delta_r50_mean"] >= 0.05).all()
            )
        )
        if beats_both:
            adds_something_models.append(m_name)

    best_rule_ap = float(
        summary_df.loc[summary_df["model"].isin(["PHL_RuleA_HWC_Opt", "PHL_RuleB_Snapshot"]), "pooled_ap"].max()
    )
    max_ml_over_best_rule = float(
        summary_df.loc[summary_df["model"].isin(list(grids.keys())), "pooled_ap"].max() - best_rule_ap
    )
    max_ci_high_vs_best = float(
        stats_df.loc[
            stats_df["phl_rule"] == (
                "PHL_RuleB_Snapshot"
                if summary_df.loc[summary_df["model"] == "PHL_RuleB_Snapshot", "pooled_ap"].iloc[0] >= summary_df.loc[summary_df["model"] == "PHL_RuleA_HWC_Opt", "pooled_ap"].iloc[0]
                else "PHL_RuleA_HWC_Opt"
            ),
            "boot_ci_95_high",
        ].max()
    )

    if adds_something_models:
        verdict = f"ML ADDS SOMETHING ({', '.join(adds_something_models)})"
    elif max_ml_over_best_rule < 0.03 and max_ci_high_vs_best < 0.05:
        verdict = "ML ADDS NOTHING"
    else:
        verdict = "INCONCLUSIVE"

    log(f"Verdict: {verdict} (max_ml_over_best_rule={max_ml_over_best_rule:+.4f}, max_ci_high={max_ci_high_vs_best:+.4f})")

    # Report markdown
    rep_lines = [
        f"# {run_id} Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Command:** `{command}`",
        f"- **All-negative Brier baseline:** `{all_neg_brier:.6f}`",
        f"- **Pre-registered Decision Verdict:** **`{verdict}`**",
        "",
        "## Model Summary",
        "",
        summary_df.round(4).to_string(index=False),
        "",
        "## Paired Statistical Tests (ML vs. PHL Rules)",
        "",
        stats_df.round(4).to_string(index=False),
        "",
    ]
    (out_dir / "summary_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        out_dir,
        run_id=run_id,
        task_id=task_id,
        command=command,
        config={"features": features, "n_outer": n_outer, "n_boot": n_boot, "smoke": smoke, "grids": grids},
        seeds=seeds,
        input_paths=[DATASET_PATH],
        extra={"verdict": verdict, "all_neg_brier": all_neg_brier},
    )
    (out_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return {"verdict": verdict, "summary": summary_df, "stats": stats_df}


def main() -> None:
    parser = argparse.ArgumentParser(description="S2-2 Primary Benchmark")
    parser.add_argument("--smoke", action="store_true", help="Run fast smoke test (2 repeats, 2-param grids, B=200).")
    args = parser.parse_args()

    df = pd.read_csv(DATASET_PATH)
    if args.smoke:
        run_benchmark(
            df=df,
            features=ENV_FEATURES,
            seeds=[101, 102],
            n_outer=5,
            n_boot=200,
            out_dir=BASE_DIR / "results" / "runs" / "s2_2_smoke",
            run_id="s2_2_smoke",
            task_id="S2-2",
            command=".sr/bin/python -m research.experiments.s2_2_primary_cv --smoke",
            smoke=True,
        )
    else:
        run_benchmark(
            df=df,
            features=ENV_FEATURES,
            seeds=list(range(101, 111)),
            n_outer=5,
            n_boot=2000,
            out_dir=BASE_DIR / "results" / "runs" / "s2_2_primary_cv",
            run_id="s2_2_primary_cv",
            task_id="S2-2",
            command=".sr/bin/python -m research.experiments.s2_2_primary_cv",
            smoke=False,
        )


if __name__ == "__main__":
    main()
