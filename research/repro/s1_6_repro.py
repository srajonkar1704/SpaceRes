"""S1-6: Isolated baseline reproducibility audit.

Reproduces:
1. Final test-set evaluation (experiments/final_test_evaluation.py)
2. 5-fold CV & nested 5x4 sigmoid calibration (notebook/01_baseline_model.ipynb cells 28-30)
3. 30 paired active learning simulations + Wilcoxon/bootstrap (experiments/active_learning.py)

Writes EXCLUSIVELY to results/runs/s1_6_repro/. Never touches existing results/ or notebook/.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import wilcoxon
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_6_repro"
DATA_PATH = BASE_DIR / "data" / "processed" / "matched_data.csv"

REF_TEST_METRICS = BASE_DIR / "results" / "final_evaluation" / "test_evaluation_metrics.csv"
REF_TEST_TOPK = BASE_DIR / "results" / "final_evaluation" / "test_top_k_results.csv"
REF_TEST_PREDS = BASE_DIR / "results" / "final_evaluation" / "test_predictions.csv"
REF_CALIB = BASE_DIR / "notebook" / "calibration" / "calibration_results.csv"
REF_AL_FINAL = BASE_DIR / "results" / "active_learning" / "final_strategy_comparison.csv"
REF_AL_PAIRED = BASE_DIR / "results" / "active_learning" / "paired_system_discovery_differences.csv"
S1_1_MANIFEST = BASE_DIR / "results" / "runs" / "s1_1_inventory" / "file_manifest.csv"

TSM_FEATURES = ["calculated_tsm"]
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
COMBINED_FEATURES = TSM_FEATURES + ENV_FEATURES


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        return subprocess.check_output(args, cwd=BASE_DIR, text=True).strip()

    return {
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "commit_short": _run(["git", "rev-parse", "--short", "HEAD"]),
        "dirty": str(bool(_run(["git", "status", "--porcelain"]))),
    }


def create_model(seed: int = 42) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=3000, class_weight="balanced", random_state=seed)),
        ]
    )


def reproduce_test_eval(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    y = data["p_habitable"]
    groups = data["hostname"]
    outer_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    dev_idx, test_idx = next(outer_cv.split(data, y, groups))
    dev_df = data.iloc[dev_idx].copy()
    test_df = data.iloc[test_idx].copy()
    assert set(dev_df["hostname"]).isdisjoint(set(test_df["hostname"]))

    y_train = dev_df["p_habitable"]
    y_test = test_df["p_habitable"]
    feat_sets = {
        "TSM-only": TSM_FEATURES,
        "Environmental-only": ENV_FEATURES,
        "Combined": COMBINED_FEATURES,
    }

    eval_rows = []
    topk_rows = []
    preds: dict[str, np.ndarray] = {}
    for name, cols in feat_sets.items():
        model = create_model(42)
        model.fit(dev_df[cols], y_train)
        probs = model.predict_proba(test_df[cols])[:, 1]
        preds[name] = probs
        labels = (probs >= 0.5).astype(int)
        eval_rows.append(
            {
                "Model": name,
                "Average Precision": average_precision_score(y_test, probs),
                "ROC-AUC": roc_auc_score(y_test, probs),
                "Brier Score": brier_score_loss(y_test, probs),
                "Precision": precision_score(y_test, labels, zero_division=0),
                "Recall": recall_score(y_test, labels, zero_division=0),
                "F1": f1_score(y_test, labels, zero_division=0),
            }
        )
        sorted_idx = np.argsort(probs)[::-1]
        for k in [10, 20, 50, 100]:
            pos_k = int(y_test.iloc[sorted_idx[:k]].sum())
            topk_rows.append(
                {
                    "Model": name,
                    "K": k,
                    "Positive Candidates": pos_k,
                    "Precision@K": pos_k / k,
                    "Recall@K": pos_k / int(y_test.sum()),
                }
            )

    pred_df = pd.DataFrame(
        {
            "hostname": test_df["hostname"].values,
            "actual_label": y_test.values,
            "TSM_only_probability": preds["TSM-only"],
            "Environmental_only_probability": preds["Environmental-only"],
            "Combined_probability": preds["Combined"],
        }
    )
    return pd.DataFrame(eval_rows), pd.DataFrame(topk_rows), pred_df


def reproduce_cv_and_calibration(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    feat_sets = {
        "TSM-only": data[TSM_FEATURES],
        "Environmental-only": data[ENV_FEATURES],
        "Combined": data[COMBINED_FEATURES],
    }
    y_arr = data["p_habitable"].to_numpy()
    groups_arr = data["hostname"].to_numpy()
    outer_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    inner_cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42)

    raw_oof: dict[str, np.ndarray] = {}
    cal_oof: dict[str, np.ndarray] = {}

    for name, X in feat_sets.items():
        r_oof = np.zeros(len(X))
        c_oof = np.zeros(len(X))
        for train_idx, test_idx in outer_cv.split(X, y_arr, groups_arr):
            X_tr, X_te = X.iloc[train_idx], X.iloc[test_idx]
            y_tr = y_arr[train_idx]
            g_tr = groups_arr[train_idx]

            inner_scores = np.zeros(len(train_idx))
            for itr, ival in inner_cv.split(X_tr, y_tr, g_tr):
                m = create_model(42)
                m.fit(X_tr.iloc[itr], y_tr[itr])
                inner_scores[ival] = m.decision_function(X_tr.iloc[ival])

            calibrator = LogisticRegression(class_weight=None, max_iter=2000)
            calibrator.fit(inner_scores.reshape(-1, 1), y_tr)

            fold_model = create_model(42)
            fold_model.fit(X_tr, y_tr)
            te_scores = fold_model.decision_function(X_te)
            r_oof[test_idx] = expit(te_scores)
            c_oof[test_idx] = calibrator.predict_proba(te_scores.reshape(-1, 1))[:, 1]

        raw_oof[name] = r_oof
        cal_oof[name] = c_oof

    calib_rows = [
        {
            "Model": "All-negative baseline",
            "Brier Score": brier_score_loss(y_arr, np.zeros(len(y_arr))),
            "Log Loss": log_loss(y_arr, np.clip(np.zeros(len(y_arr)), 1e-15, 1 - 1e-15)),
        }
    ]
    cv_rows = []
    for name in feat_sets:
        calib_rows.append(
            {
                "Model": f"{name} (Uncalibrated)",
                "Brier Score": brier_score_loss(y_arr, raw_oof[name]),
                "Log Loss": log_loss(y_arr, raw_oof[name]),
            }
        )
        calib_rows.append(
            {
                "Model": f"{name} (Calibrated)",
                "Brier Score": brier_score_loss(y_arr, cal_oof[name]),
                "Log Loss": log_loss(y_arr, cal_oof[name]),
            }
        )
        ap = average_precision_score(y_arr, raw_oof[name])
        brier = brier_score_loss(y_arr, raw_oof[name])
        s_idx = np.argsort(raw_oof[name])[::-1]
        cv_row: dict[str, Any] = {"Model": name, "OOF_AP": ap, "OOF_Brier": brier}
        for k in [10, 20, 50, 100]:
            pos_k = int(y_arr[s_idx[:k]].sum())
            cv_row[f"P@{k}"] = pos_k / k
            cv_row[f"R@{k}"] = pos_k / int(y_arr.sum())
        cv_rows.append(cv_row)

    return pd.DataFrame(calib_rows), pd.DataFrame(cv_rows)


def reproduce_active_learning(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    outer_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    dev_idx, _ = next(outer_cv.split(data, data["p_habitable"], data["hostname"]))
    dev = data.iloc[dev_idx].copy()

    n_sims = 30
    batch_size = 10
    total_budget = 50
    n_rounds = total_budget // batch_size

    sim_seeds: list[int] = []
    cand_seed = 42
    while len(sim_seeds) < n_sims:
        init_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=cand_seed)
        _, init_idx = next(init_cv.split(dev, dev["p_habitable"], dev["hostname"]))
        init_df = dev.iloc[init_idx]
        pos_sys = init_df.loc[init_df["p_habitable"] == 1, "hostname"].nunique()
        if init_df["p_habitable"].nunique() == 2 and pos_sys >= 2:
            sim_seeds.append(cand_seed)
        cand_seed += 1

    all_rows = []
    for sim_num, seed in enumerate(sim_seeds, start=1):
        init_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        unl_idx, init_idx = next(init_cv.split(dev, dev["p_habitable"], dev["hostname"]))
        init_labeled = dev.iloc[init_idx].copy()
        unl_data = dev.iloc[unl_idx].copy()
        unl_feat = unl_data.drop(columns=["p_habitable"]).copy()
        oracle = unl_data[["p_habitable"]].copy()

        rng = np.random.default_rng(seed)

        # Random
        r_lab = init_labeled.copy()
        r_unl = unl_feat.copy()
        for rnd in range(1, n_rounds + 1):
            avail = r_unl["hostname"].unique().tolist()
            sel = rng.choice(avail, size=batch_size, replace=False).tolist()
            newly = r_unl[r_unl["hostname"].isin(sel)].copy().join(oracle, how="left")
            r_lab = pd.concat([r_lab, newly], ignore_index=True)
            r_unl = r_unl[~r_unl["hostname"].isin(sel)]
            all_rows.append(
                {
                    "simulation": sim_num,
                    "seed": seed,
                    "strategy": "Random",
                    "round": rnd,
                    "systems_acquired": rnd * batch_size,
                    "records_acquired": len(r_lab) - len(init_labeled),
                    "cumulative_positives": int(r_lab["p_habitable"].sum()),
                    "cumulative_positive_systems": int(r_lab.loc[r_lab["p_habitable"] == 1, "hostname"].nunique()),
                }
            )

        # Uncertainty
        u_lab = init_labeled.copy()
        u_unl = unl_feat.copy()
        for rnd in range(1, n_rounds + 1):
            model = create_model(seed)
            model.fit(u_lab[ENV_FEATURES], u_lab["p_habitable"])
            probs = model.predict_proba(u_unl[ENV_FEATURES])[:, 1]
            scored = u_unl.copy()
            scored["uncertainty"] = 1 - 2 * np.abs(probs - 0.5)
            sel = scored.groupby("hostname")["uncertainty"].mean().sort_values(ascending=False).head(batch_size).index.tolist()
            newly = u_unl[u_unl["hostname"].isin(sel)].copy().join(oracle, how="left")
            u_lab = pd.concat([u_lab, newly], ignore_index=True)
            u_unl = u_unl[~u_unl["hostname"].isin(sel)]
            all_rows.append(
                {
                    "simulation": sim_num,
                    "seed": seed,
                    "strategy": "Uncertainty",
                    "round": rnd,
                    "systems_acquired": rnd * batch_size,
                    "records_acquired": len(u_lab) - len(init_labeled),
                    "cumulative_positives": int(u_lab["p_habitable"].sum()),
                    "cumulative_positive_systems": int(u_lab.loc[u_lab["p_habitable"] == 1, "hostname"].nunique()),
                }
            )

    res_df = pd.DataFrame(all_rows)
    final_df = res_df[res_df["systems_acquired"] == total_budget]
    paired = final_df.pivot(index="simulation", columns="strategy", values="cumulative_positive_systems")
    paired["uncertainty_minus_random"] = paired["Uncertainty"] - paired["Random"]
    stat, pval = wilcoxon(paired["Uncertainty"], paired["Random"], alternative="greater")

    boot_rng = np.random.default_rng(42)
    diffs = paired["uncertainty_minus_random"].to_numpy()
    boot_means = [boot_rng.choice(diffs, size=len(diffs), replace=True).mean() for _ in range(10000)]
    ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])

    final_summary = final_df.groupby("strategy")[["records_acquired", "cumulative_positives", "cumulative_positive_systems"]].agg(
        ["mean", "std", "median"]
    )
    al_stats = {
        "seeds": sim_seeds,
        "mean_diff": float(diffs.mean()),
        "std_diff": float(diffs.std(ddof=1)),
        "median_diff": float(np.median(diffs)),
        "wilcoxon_stat": float(stat),
        "wilcoxon_p": float(pval),
        "bootstrap_95_ci": [float(ci_low), float(ci_high)],
        "uncertainty_better": int((diffs > 0).sum()),
        "equal": int((diffs == 0).sum()),
        "random_better": int((diffs < 0).sum()),
        "random_mean_records": float(final_summary.loc["Random", ("records_acquired", "mean")]),
        "uncertainty_mean_records": float(final_summary.loc["Uncertainty", ("records_acquired", "mean")]),
        "random_mean_pos_sys": float(final_summary.loc["Random", ("cumulative_positive_systems", "mean")]),
        "uncertainty_mean_pos_sys": float(final_summary.loc["Uncertainty", ("cumulative_positive_systems", "mean")]),
    }
    return res_df, paired, al_stats


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-6 isolated baseline reproducibility audit.")
    data = pd.read_csv(DATA_PATH)

    # 1. Test evaluation reproduction
    eval_df, topk_df, pred_df = reproduce_test_eval(data)
    eval_df.to_csv(OUT_DIR / "repro_test_evaluation_metrics.csv", index=False)
    topk_df.to_csv(OUT_DIR / "repro_test_top_k_results.csv", index=False)
    pred_df.to_csv(OUT_DIR / "repro_test_predictions.csv", index=False)

    ref_eval = pd.read_csv(REF_TEST_METRICS)
    ref_topk = pd.read_csv(REF_TEST_TOPK)
    ref_preds = pd.read_csv(REF_TEST_PREDS)

    eval_max_diff = float(
        np.max(np.abs(eval_df.drop(columns=["Model"]).to_numpy() - ref_eval.drop(columns=["Model"]).to_numpy()))
    )
    topk_max_diff = float(
        np.max(np.abs(topk_df.drop(columns=["Model"]).to_numpy() - ref_topk.drop(columns=["Model"]).to_numpy()))
    )
    preds_max_diff = float(
        np.max(
            np.abs(
                pred_df[["TSM_only_probability", "Environmental_only_probability", "Combined_probability"]].to_numpy()
                - ref_preds[["TSM_only_probability", "Environmental_only_probability", "Combined_probability"]].to_numpy()
            )
        )
    )
    log(f"Test eval max abs diffs: metrics={eval_max_diff:.3e}, topk={topk_max_diff:.3e}, preds={preds_max_diff:.3e}")

    # 2. CV + Calibration reproduction
    calib_df, cv_df = reproduce_cv_and_calibration(data)
    calib_df.to_csv(OUT_DIR / "repro_calibration_results.csv", index=False)
    cv_df.to_csv(OUT_DIR / "repro_cv_metrics.csv", index=False)

    ref_calib = pd.read_csv(REF_CALIB)
    calib_max_diff = float(
        np.max(np.abs(calib_df.drop(columns=["Model"]).to_numpy() - ref_calib.drop(columns=["Model"]).to_numpy()))
    )
    log(f"Calibration max abs diff vs notebook/calibration/calibration_results.csv: {calib_max_diff:.3e}")

    # 3. Active learning reproduction
    al_df, paired_df, al_stats = reproduce_active_learning(data)
    al_df.to_csv(OUT_DIR / "repro_active_learning_results.csv", index=False)
    paired_df.to_csv(OUT_DIR / "repro_paired_differences.csv")

    ref_paired = pd.read_csv(REF_AL_PAIRED)
    al_paired_max_diff = float(
        np.max(
            np.abs(
                paired_df[["Random", "Uncertainty", "uncertainty_minus_random"]].to_numpy()
                - ref_paired[["Random", "Uncertainty", "uncertainty_minus_random"]].to_numpy()
            )
        )
    )
    log(
        f"Active learning paired max diff={al_paired_max_diff:.3e}; "
        f"mean_pos_sys: Rand={al_stats['random_mean_pos_sys']:.4f}, Unc={al_stats['uncertainty_mean_pos_sys']:.4f}; "
        f"W={al_stats['wilcoxon_stat']}, p={al_stats['wilcoxon_p']:.3e}"
    )

    # 4. Integrity check against S1-1 SHA-256 manifest
    manifest = pd.read_csv(S1_1_MANIFEST)
    integrity_mismatches = []
    for _, r in manifest.iterrows():
        p = BASE_DIR / r["path"]
        if not p.exists() or sha256_file(p) != r["sha256"]:
            integrity_mismatches.append(r["path"])
    log(f"S1-1 manifest integrity mismatches: {len(integrity_mismatches)}")

    # Side-by-side comparison table
    comp_rows = []
    for i in range(len(eval_df)):
        m = eval_df.loc[i, "Model"]
        for col in ["Average Precision", "ROC-AUC", "Brier Score", "Precision", "Recall", "F1"]:
            v_rep = float(ref_eval.loc[i, col])
            v_new = float(eval_df.loc[i, col])
            comp_rows.append({"suite": "Test Eval", "item": f"{m} | {col}", "reported": v_rep, "reproduced": v_new, "abs_diff": abs(v_new - v_rep)})
    for i in range(len(calib_df)):
        m = calib_df.loc[i, "Model"]
        for col in ["Brier Score", "Log Loss"]:
            v_rep = float(ref_calib.loc[i, col])
            v_new = float(calib_df.loc[i, col])
            comp_rows.append({"suite": "Calibration (5x4 OOF)", "item": f"{m} | {col}", "reported": v_rep, "reproduced": v_new, "abs_diff": abs(v_new - v_rep)})
    comp_rows.extend([
        {"suite": "Active Learning", "item": "Random | Mean cum pos systems", "reported": 4.766666666666667, "reproduced": al_stats["random_mean_pos_sys"], "abs_diff": abs(al_stats["random_mean_pos_sys"] - 4.766666666666667)},
        {"suite": "Active Learning", "item": "Uncertainty | Mean cum pos systems", "reported": 9.066666666666666, "reproduced": al_stats["uncertainty_mean_pos_sys"], "abs_diff": abs(al_stats["uncertainty_mean_pos_sys"] - 9.066666666666666)},
        {"suite": "Active Learning", "item": "Random | Mean records acquired", "reported": 65.76666666666667, "reproduced": al_stats["random_mean_records"], "abs_diff": abs(al_stats["random_mean_records"] - 65.76666666666667)},
        {"suite": "Active Learning", "item": "Uncertainty | Mean records acquired", "reported": 71.0, "reproduced": al_stats["uncertainty_mean_records"], "abs_diff": abs(al_stats["uncertainty_mean_records"] - 71.0)},
        {"suite": "Active Learning", "item": "Wilcoxon statistic", "reported": 465.0, "reproduced": al_stats["wilcoxon_stat"], "abs_diff": abs(al_stats["wilcoxon_stat"] - 465.0)},
    ])
    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(OUT_DIR / "repro_comparison.csv", index=False)

    # Markdown report
    lines = [
        "# S1-6 Isolated Baseline Reproducibility Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Command:** `.sr/bin/python research/repro/s1_6_repro.py`",
        f"- **Dataset:** `data/processed/matched_data.csv` (SHA-256: `{sha256_file(DATA_PATH)}`)",
        f"- **Existing-file integrity check (vs S1-1 39-file manifest):** **{len(integrity_mismatches)} mismatches** (0 files overwritten).",
        "",
        "## 1. Max Absolute Numerical Differences",
        "",
        f"- Test evaluation metrics (`results/final_evaluation/test_evaluation_metrics.csv`): **`{eval_max_diff:.3e}`**",
        f"- Test Top-K results (`results/final_evaluation/test_top_k_results.csv`): **`{topk_max_diff:.3e}`**",
        f"- Test predictions (`results/final_evaluation/test_predictions.csv`): **`{preds_max_diff:.3e}`**",
        f"- Nested 5×4 OOF calibration (`notebook/calibration/calibration_results.csv`): **`{calib_max_diff:.3e}`**",
        f"- Active learning paired diffs (`results/active_learning/paired_system_discovery_differences.csv`): **`{al_paired_max_diff:.3e}`**",
        "",
        "## 2. CV Metrics (vs `reports/experimental_results.md` §4)",
        "",
        cv_df.to_string(index=False),
        "",
        "## 3. Active Learning Stats (vs `reports/experimental_results.md` §6)",
        "",
        f"- Mean paired diff: **{al_stats['mean_diff']:.4f}** (SD **{al_stats['std_diff']:.4f}**, median **{al_stats['median_diff']:.1f}**)",
        f"- Wilcoxon signed-rank: `W = {al_stats['wilcoxon_stat']}`, `p = {al_stats['wilcoxon_p']:.3e}`",
        f"- 95% bootstrap CI: `[{al_stats['bootstrap_95_ci'][0]:.4f}, {al_stats['bootstrap_95_ci'][1]:.4f}]`",
        f"- Wins: Uncertainty **{al_stats['uncertainty_better']}**, Equal **{al_stats['equal']}**, Random **{al_stats['random_better']}**",
        "",
        "## 4. `ResDA/04_tsm_analysis.R` Static Non-Reproducibility Audit",
        "",
        "1. Live NASA TAP query (`https://exoplanetarchive.ipac.caltech.edu/TAP/sync`) with **no retrieval date** recorded.",
        "2. Line 211 references undefined `additional_columns`.",
        "3. Line 498 references `comparison` before `comparison` is created at line 572.",
        "4. Line 730 references `data` without loading `PHL-EC.csv` in that script.",
        "5. Lines 338–355 merge `flag_data` twice, creating `tran_flag.x` and `tran_flag.y`.",
        "",
    ]
    (OUT_DIR / "repro_report.md").write_text("\n".join(lines), encoding="utf-8")

    metadata = {
        "run_id": "s1_6_repro",
        "task_id": "S1-6",
        "command": ".sr/bin/python research/repro/s1_6_repro.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "data_sha256": sha256_file(DATA_PATH),
        "max_diffs": {
            "test_metrics": eval_max_diff,
            "test_topk": topk_max_diff,
            "test_preds": preds_max_diff,
            "calibration": calib_max_diff,
            "al_paired": al_paired_max_diff,
        },
        "integrity_mismatches": integrity_mismatches,
        "al_stats": al_stats,
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-6 isolated reproducibility audit complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
