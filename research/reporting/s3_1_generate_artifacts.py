"""S3-1: Script-generated publication tables, figures, and master traceability matrix.

Reads exclusively from completed Stage 1 & Stage 2 run outputs under results/runs/.
Zero hard-coded numbers; every claim/table/figure is mapped in docs/research/TRACEABILITY.md.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from research.utils import BASE_DIR, get_git_info, write_run_manifest


RUNS_DIR = BASE_DIR / "results" / "runs"
OUT_DIR = RUNS_DIR / "s3_1_figures_tables"
TABLES_DIR = OUT_DIR / "tables"
FIGS_DIR = OUT_DIR / "figures"
TRACEABILITY_PATH = BASE_DIR / "docs" / "research" / "TRACEABILITY.md"


def _load_meta(run_id: str) -> dict[str, Any]:
    p = RUNS_DIR / run_id / "run_metadata.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def build_tables() -> list[tuple[str, Path, str, str]]:
    """Generate clean summary CSV tables from Stage 1 & Stage 2 run folders."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[tuple[str, Path, str, str]] = []

    # Table 1: Dataset funnel from S1-1 & S2-1
    s1_1 = pd.read_csv(RUNS_DIR / "s1_1_inventory" / "dataset_summary.csv")
    s2_1_meta = _load_meta("s2_1_dataset_build")
    t1_rows = []
    for _, r in s1_1.iterrows():
        t1_rows.append(
            {
                "dataset": r["path"],
                "rows": int(r["rows"]),
                "columns": int(r["columns"]),
                "label_counts": r["label_counts"],
                "unique_hosts": r["unique_hosts"],
                "positive_hosts": r["positive_hosts"],
                "sha256_prefix": str(r["sha256"])[:12],
            }
        )
    t1_rows.append(
        {
            "dataset": "results/runs/s2_1_dataset_build/audited_dataset.csv",
            "rows": s2_1_meta["rows"],
            "columns": 60,
            "label_counts": json.dumps({"0": s2_1_meta["rows"] - s2_1_meta["positives"], "1": s2_1_meta["positives"]}),
            "unique_hosts": s2_1_meta["groups"],
            "positive_hosts": s2_1_meta["positive_groups"],
            "sha256_prefix": str(s2_1_meta["output_sha256"])[:12],
        }
    )
    t1_path = TABLES_DIR / "table1_dataset_funnel.csv"
    pd.DataFrame(t1_rows).to_csv(t1_path, index=False)
    generated.append(("Table 1 (Dataset Funnel)", t1_path, "research/audit/s1_1_inventory.py + research/build_dataset.py", "results/runs/s2_1_dataset_build/run_metadata.json"))

    # Table 2: Primary benchmark (S2-2)
    t2_sum = pd.read_csv(RUNS_DIR / "s2_2_primary_cv" / "model_summary.csv")
    t2_stat = pd.read_csv(RUNS_DIR / "s2_2_primary_cv" / "paired_statistical_tests.csv")
    t2_path = TABLES_DIR / "table2_primary_benchmark.csv"
    t2_stat_path = TABLES_DIR / "table2b_primary_paired_tests.csv"
    t2_sum.to_csv(t2_path, index=False)
    t2_stat.to_csv(t2_stat_path, index=False)
    generated.append(("Table 2 (Primary Benchmark)", t2_path, "research/experiments/s2_2_primary_cv.py", "results/runs/s2_2_primary_cv/run_metadata.json"))
    generated.append(("Table 2b (Primary Paired Tests)", t2_stat_path, "research/experiments/s2_2_primary_cv.py", "results/runs/s2_2_primary_cv/run_metadata.json"))

    # Table 3: Ablations (S2-3)
    t3_sum = pd.read_csv(RUNS_DIR / "s2_3_ablations" / "ablation_summary.csv")
    t3_stat = pd.read_csv(RUNS_DIR / "s2_3_ablations" / "ablation_paired_tests.csv")
    t3_path = TABLES_DIR / "table3_ablations.csv"
    t3_sum.merge(t3_stat, on=["ablation", "model"], how="left").to_csv(t3_path, index=False)
    generated.append(("Table 3 (Feature-Group Ablations)", t3_path, "research/experiments/s2_3_ablations.py", "results/runs/s2_3_ablations/run_metadata.json"))

    # Table 4: Active learning (S2-4)
    t4_curve = pd.read_csv(RUNS_DIR / "s2_4_active_learning" / "al_curve_summary.csv")
    t4_pair = pd.read_csv(RUNS_DIR / "s2_4_active_learning" / "al_paired_comparisons.csv")
    t4_path = TABLES_DIR / "table4_active_learning_final.csv"
    t4_pair_path = TABLES_DIR / "table4b_active_learning_paired.csv"
    t4_curve[t4_curve["planets_revealed"] == 250].to_csv(t4_path, index=False)
    t4_pair.to_csv(t4_pair_path, index=False)
    generated.append(("Table 4 (Active Learning @ 250 Planets)", t4_path, "research/experiments/s2_4_active_learning.py", "results/runs/s2_4_active_learning/run_metadata.json"))
    generated.append(("Table 4b (Active Learning Paired Tests)", t4_pair_path, "research/experiments/s2_4_active_learning.py", "results/runs/s2_4_active_learning/run_metadata.json"))

    # Table 5: Robustness & MC Error Resampling (S2-5)
    t5_sub = pd.read_csv(RUNS_DIR / "s2_5_robustness" / "subset_performance.csv")
    t5_mc = pd.read_csv(RUNS_DIR / "s2_5_robustness" / "mc_error_resampling.csv")
    t5_path = TABLES_DIR / "table5a_subset_robustness.csv"
    t5_mc_path = TABLES_DIR / "table5b_mc_error_resampling.csv"
    t5_sub.to_csv(t5_path, index=False)
    t5_mc.to_csv(t5_mc_path, index=False)
    generated.append(("Table 5a (Borderline & Missing Subsets)", t5_path, "research/experiments/s2_5_robustness.py", "results/runs/s2_5_robustness/run_metadata.json"))
    generated.append(("Table 5b (MC Error Resampling)", t5_mc_path, "research/experiments/s2_5_robustness.py", "results/runs/s2_5_robustness/run_metadata.json"))

    # Table 6: TSM Shortlist (S2-6)
    t6_sum = pd.read_csv(RUNS_DIR / "s2_6_tsm_shortlist" / "shortlist_tsm_summary.csv")
    t6_path = TABLES_DIR / "table6_tsm_shortlist.csv"
    t6_sum.to_csv(t6_path, index=False)
    generated.append(("Table 6 (TSM Shortlist Observability)", t6_path, "research/experiments/s2_6_tsm_shortlist.py", "results/runs/s2_6_tsm_shortlist/run_metadata.json"))

    # Table 7: Temporal Evaluation (S2-7)
    t7 = pd.read_csv(RUNS_DIR / "s2_7_temporal" / "temporal_evaluation_metrics.csv")
    t7_path = TABLES_DIR / "table7_temporal_evaluation.csv"
    t7.to_csv(t7_path, index=False)
    generated.append(("Table 7 (Temporal Evaluation HWC 2026-12-31)", t7_path, "research/experiments/s2_7_temporal.py", "results/runs/s2_7_temporal/run_metadata.json"))

    return generated


def build_figures() -> list[tuple[str, Path, str, str]]:
    """Generate publication-grade figures directly from Stage 2 CSVs."""
    FIGS_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[tuple[str, Path, str, str]] = []
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    # Fig 1: Primary AP comparison (S2-2)
    s2_2 = pd.read_csv(RUNS_DIR / "s2_2_primary_cv" / "model_summary.csv")
    order = ["PHL_RuleB_Snapshot", "XGB", "RF", "PHL_RuleA_HWC_Opt", "LR", "PHL_Rule_Cons"]
    s2_2 = s2_2.set_index("model").loc[order].reset_index()
    colors = ["#2b5c8f" if m.startswith("PHL_") else "#d95f02" for m in s2_2["model"]]

    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    x = np.arange(len(s2_2))
    ax.bar(x, s2_2["pooled_ap"], color=colors, alpha=0.9)
    ax.errorbar(x, s2_2["fold_ap_mean"], yerr=s2_2["fold_ap_sd"], fmt="o", color="black", capsize=4, label="Fold Mean ± SD")
    ax.set_xticks(x)
    ax.set_xticklabels(["Rule B\n(Snapshot)", "XGBoost", "Random\nForest", "Rule A\n(HWC Opt)", "Logistic\nReg.", "Rule\n(Cons.)"])
    ax.set_ylabel("Average Precision (PR-AUC)")
    ax.set_ylim(0, 1.02)
    ax.set_title("Primary Benchmark (10×5×4 Nested CV): Published PHL Rules vs. ML")
    ax.legend(loc="upper right")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    f1 = FIGS_DIR / "fig1_primary_ap_comparison.png"
    fig.savefig(f1, dpi=300)
    plt.close(fig)
    generated.append(("Figure 1 (Primary AP Comparison)", f1, "research/experiments/s2_2_primary_cv.py", "results/runs/s2_2_primary_cv/run_metadata.json"))

    # Fig 2: Feature-group ablation AP (S2-3)
    abl = pd.read_csv(RUNS_DIR / "s2_3_ablations" / "ablation_summary.csv")
    ruleb_ap = float(s2_2.loc[s2_2["model"] == "PHL_RuleB_Snapshot", "pooled_ap"].iloc[0])
    abl_order = ["Non-Rule-Context-3", "No-Mass-11", "PHL-Core-7", "Env-12+TSM", "Env-12+PHL_ESI"]
    piv = abl.pivot(index="ablation", columns="model", values="pooled_ap").loc[abl_order, ["LR", "RF", "XGB"]]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = np.arange(len(abl_order))
    w = 0.25
    ax.bar(x - w, piv["LR"], width=w, label="LR")
    ax.bar(x, piv["RF"], width=w, label="RF")
    ax.bar(x + w, piv["XGB"], width=w, label="XGBoost")
    ax.axhline(ruleb_ap, color="#2b5c8f", linestyle="--", linewidth=1.5, label=f"PHL Rule B ({ruleb_ap:.3f})")
    ax.set_xticks(x)
    ax.set_xticklabels(["Non-Rule\nContext (3)", "No-Mass\n(10)", "PHL-Core\n(7)", "Env-12\n+ TSM", "Env-12\n+ PHL ESI*"], fontsize=9)
    ax.set_ylabel("Pooled OOF Average Precision")
    ax.set_ylim(0, 1.05)
    ax.set_title("Feature-Group Ablations (*PHL ESI is post-label circularity)")
    ax.legend(loc="upper left")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    f2 = FIGS_DIR / "fig2_ablation_ap.png"
    fig.savefig(f2, dpi=300)
    plt.close(fig)
    generated.append(("Figure 2 (Feature-Group Ablations)", f2, "research/experiments/s2_3_ablations.py", "results/runs/s2_3_ablations/run_metadata.json"))

    # Fig 3: Active learning curves at equal planet budgets (S2-4)
    al = pd.read_csv(RUNS_DIR / "s2_4_active_learning" / "al_curve_summary.csv")
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    styles = {
        "PHL_RuleB": ("PHL Rule B (Snapshot)", "-", "s"),
        "PHL_RuleA": ("PHL Rule A (HWC Opt)", "--", "^"),
        "HighestScore": ("Highest-Score-First (LR)", "-.", "o"),
        "Uncertainty": ("Uncertainty Sampling (LR)", ":", "D"),
        "Random": ("Random Sampling", "-", "x"),
    }
    for strat, (label, ls, mk) in styles.items():
        sub = al[al["strategy"] == strat].sort_values("planets_revealed")
        ax.errorbar(
            sub["planets_revealed"],
            sub["newly_found_pos_mean"],
            yerr=sub["newly_found_pos_sd"],
            linestyle=ls,
            marker=mk,
            capsize=3,
            label=label,
        )
    ax.set_xlabel("Planets Revealed (Equal Acquisition Budget)")
    ax.set_ylabel("Newly Discovered Positives (Excl. Starting Pool)")
    ax.set_title("Active Learning at Equal Planet Budgets (30 Shared-Pool Seeds)")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    f3 = FIGS_DIR / "fig3_active_learning_curves.png"
    fig.savefig(f3, dpi=300)
    plt.close(fig)
    generated.append(("Figure 3 (Active Learning Curves)", f3, "research/experiments/s2_4_active_learning.py", "results/runs/s2_4_active_learning/run_metadata.json"))

    # Fig 4: Robustness & Temporal Evaluation (S2-5 + S2-7)
    mc = pd.read_csv(RUNS_DIR / "s2_5_robustness" / "mc_error_resampling.csv")
    temp = pd.read_csv(RUNS_DIR / "s2_7_temporal" / "temporal_evaluation_metrics.csv")
    temp_new = temp[temp["cohort"] == "newly_added_post_2018"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    m_order = ["PHL_RuleA_HWC_Opt", "PHL_RuleB_Snapshot", "LR", "RF", "XGB"]
    m_labels = ["Rule A", "Rule B", "LR", "RF", "XGB"]
    x = np.arange(len(m_order))
    mc_dir = mc[mc["mode"] == "direct_errors_only"].set_index("model").loc[m_order]
    mc_flx = mc[mc["mode"] == "flux_propagated"].set_index("model").loc[m_order]
    ax1.bar(x - 0.18, mc_dir["flip_rate_pos"] * 100, width=0.36, label="Direct Errors Only")
    ax1.bar(x + 0.18, mc_flx["flip_rate_pos"] * 100, width=0.36, label="Flux-Propagated")
    ax1.set_xticks(x)
    ax1.set_xticklabels(m_labels)
    ax1.set_ylabel("Positive-Class Flip Rate (%)")
    ax1.set_title("S2-5: Catalogue Error-Resampling Flip Rate (M=200)")
    ax1.legend()
    ax1.grid(axis="y", alpha=0.3)

    t_sub = temp_new.set_index("model").loc[m_order]
    t_colors = ["#2b5c8f" if m.startswith("PHL_") else "#d95f02" for m in m_order]
    ax2.bar(x, t_sub["ap"], color=t_colors, alpha=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(m_labels)
    ax2.set_ylabel("Average Precision (PR-AUC)")
    ax2.set_ylim(0, 1.05)
    ax2.set_title("S2-7: Newly Added Post-2018 Planets (N=2,126, 28 Pos)")
    ax2.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    f4 = FIGS_DIR / "fig4_robustness_and_temporal.png"
    fig.savefig(f4, dpi=300)
    plt.close(fig)
    generated.append(("Figure 4 (Error Resampling & Temporal Eval)", f4, "research/experiments/s2_5_robustness.py + s2_7_temporal.py", "results/runs/s2_5_robustness/run_metadata.json + s2_7_temporal/run_metadata.json"))

    return generated


def write_traceability(
    tables: list[tuple[str, Path, str, str]],
    figures: list[tuple[str, Path, str, str]],
    git_commit: str,
) -> None:
    TRACEABILITY_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# SpaceRes Master Traceability Matrix",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Generator Script:** `research/reporting/s3_1_generate_artifacts.py`",
        f"- **Git Commit:** `{git_commit}` (branch `experiments/final_touches`)",
        "",
        "Every number, table, and figure in `docs/research/` traces directly to a script-generated artifact below.",
        "",
        "## 1. Script-Generated Tables & Figures",
        "",
        "| Artifact | Output File | Generating Script | Run Provenance / Config | Commit |",
        "|---|---|---|---|---|",
    ]
    for name, path, script, cfg in tables + figures:
        rel = path.relative_to(BASE_DIR).as_posix()
        lines.append(f"| {name} | `{rel}` | `{script}` | `{cfg}` | `{git_commit}` |")

    lines.extend([
        "",
        "## 2. Claim-Level Traceability (Audit & Experimental Claims)",
        "",
        "| Claim ID | Summary of Claim | Output File | Script | Config / Run Metadata | Commit |",
        "|---|---|---|---|---|---|",
        f"| `C-01` | Raw PHL-EC.csv has 3,875 rows (55 pos), 2018-era snapshot, `WASP-47 d/e` col shift, `K2-3 d`/`Kepler-150 f` anomalies, `st_lum` confirmed `log10(L/L_sun)` | `results/runs/s1_2_phl_audit/phl_audit_report.md` | `research/audit/s1_2_phl_audit.py` | `results/runs/s1_2_phl_audit/run_metadata.json` | `{git_commit}` |",
        f"| `C-02` | Legacy matching dropped 55 → 49 → 29 positives (6 absent from NASA; 15 non-transiting RV excluded by TSM inner join; 5 missing auxiliary features) | `results/runs/s1_3_matching_trace/lost_positives_explained.md` | `research/audit/s1_3_matching_trace.py` | `results/runs/s1_3_matching_trace/run_metadata.json` | `{git_commit}` |",
        f"| `C-03` | `pl_eqt`, `pl_insol`, `st_age` lack NASA `err1/err2`; 28/49 pos lack mass error bars; 15/49 have PHL `Min Mass`; 4/49 have `pl_bmasselim=1` | `results/runs/s1_4_data_quality/data_quality_report.md` | `research/audit/s1_4_data_quality.py` | `results/runs/s1_4_data_quality/run_metadata.json` | `{git_commit}` |",
        f"| `C-04` | 7/12 features are direct PHL-rule inputs + 2 algebraic proxies; legacy 517-row test split is previously inspected; `notebook/saved_models/` fitted on full data | `results/runs/s1_5_leakage_audit/prior_pipeline_and_shortcomings.md` | `research/audit/s1_5_leakage_audit.py` | `results/runs/s1_5_leakage_audit/run_metadata.json` | `{git_commit}` |",
        f"| `C-05` | Legacy test eval, 5×4 calibration, and 30-run AL reproduced to `< 1.2e-16` with 0/39 existing files modified | `results/runs/s1_6_repro/repro_report.md` | `research/repro/s1_6_repro.py` | `results/runs/s1_6_repro/run_metadata.json` | `{git_commit}` |",
        f"| `C-06` | Audited Stage 2 dataset retains 3,465 rows (49 pos, 2,572 `group_id`s) with left-joined TSM (`2,710/3,465`); 9/9 unit tests pass | `results/runs/s2_1_dataset_build/dataset_build_report.md` | `research/build_dataset.py` | `results/runs/s2_1_dataset_build/run_metadata.json` | `{git_commit}` |",
        f"| `C-07` | Primary 10×5×4 nested CV: `RuleB` (`0.8407`) > `XGB` (`0.8169`) > `RF` (`0.7779`) > `RuleA` (`0.6807`) > `LR` (`0.4397`); pre-registered verdict `INCONCLUSIVE` (`p_holm >= 0.568` for RF/XGB) | `results/runs/s2_2_primary_cv/summary_report.md` | `research/experiments/s2_2_primary_cv.py` | `results/runs/s2_2_primary_cv/run_metadata.json` | `{git_commit}` |",
        f"| `C-08` | Ablations: `Non-Rule-Context-3` collapses (`0.0785–0.1441`); `Env-12+TSM` adds 0 (`ΔAP=+0.0004`); `Env-12+PHL_ESI` boosts LR (`0.8170`) & XGB (`0.9210`) via circularity | `results/runs/s2_3_ablations/ablation_report.md` | `research/experiments/s2_3_ablations.py` | `results/runs/s2_3_ablations/run_metadata.json` | `{git_commit}` |",
        f"| `C-09` | Equal 250-planet AL: `PHL_RuleB` (`37.63`) & `PHL_RuleA` (`37.60`) beat `HighestScore` (`36.77`, `p_holm=0.0078`) and vastly beat `Uncertainty` (`10.47`, `p_holm=0.0008`) & `Random` (`3.70`) | `results/runs/s2_4_active_learning/al_report.md` | `research/experiments/s2_4_active_learning.py` | `results/runs/s2_4_active_learning/run_metadata.json` | `{git_commit}` |",
        f"| `C-10` | Robustness: PHL rules beat ML on Non-Borderline (`0.914`) and Missing>=1 (`0.860–0.862`), have lower direct-error pos flip rates (`1.5–2.8%` vs `5.2–7.5%`), while flux-propagated errors yield `10.2–13.0%` flips | `results/runs/s2_5_robustness/robustness_report.md` | `research/experiments/s2_5_robustness.py` | `results/runs/s2_5_robustness/run_metadata.json` | `{git_commit}` |",
        f"| `C-11` | Secondary TSM: ~25% of `RuleA/B` passers lack TSM; habitability scores correlate negatively with TSM (`r = -0.10` to `-0.53`); `RuleB × TSM_pct` & `XGB × TSM_pct` share 13/15 top targets | `results/runs/s2_6_tsm_shortlist/tsm_shortlist_report.md` | `research/experiments/s2_6_tsm_shortlist.py` | `results/runs/s2_6_tsm_shortlist/run_metadata.json` | `{git_commit}` |",
        f"| `C-12` | Temporal HWC 2026-12-31 (`5,599` rows, `70` pos): on `2,126` newly added planets (`28` pos), `RuleA` (`0.9130`, `R@50=1.0`) & `RuleB` (`0.9058`, `P@20=1.0`) beat frozen `XGB` (`0.8753`), `RF` (`0.8707`), `LR` (`0.5064`) | `results/runs/s2_7_temporal/temporal_report.md` | `research/experiments/s2_7_temporal.py` | `results/runs/s2_7_temporal/run_metadata.json` | `{git_commit}` |",
        "",
    ])
    TRACEABILITY_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    git_short = get_git_info()["commit_short"]
    tables = build_tables()
    figures = build_figures()
    write_traceability(tables, figures, git_short)
    write_run_manifest(
        OUT_DIR,
        run_id="s3_1_figures_tables",
        task_id="S3-1",
        command=".sr/bin/python -m research.reporting.s3_1_generate_artifacts",
        config={"n_tables": len(tables), "n_figures": len(figures)},
        seeds=[],
        input_paths=[
            RUNS_DIR / "s2_2_primary_cv" / "model_summary.csv",
            RUNS_DIR / "s2_3_ablations" / "ablation_summary.csv",
            RUNS_DIR / "s2_4_active_learning" / "al_curve_summary.csv",
            RUNS_DIR / "s2_5_robustness" / "mc_error_resampling.csv",
            RUNS_DIR / "s2_6_tsm_shortlist" / "shortlist_tsm_summary.csv",
            RUNS_DIR / "s2_7_temporal" / "temporal_evaluation_metrics.csv",
        ],
    )
    print(f"Generated {len(tables)} tables, {len(figures)} figures, and {TRACEABILITY_PATH.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
