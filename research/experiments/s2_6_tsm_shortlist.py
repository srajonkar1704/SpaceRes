"""S2-6: Secondary TSM shortlist observability analysis.

Implements frozen METHODOLOGY.md (§9):
- Analyses TSM (calculated_tsm and pl_tsm) strictly as a separate atmospheric
  observability score on candidate shortlists from PHL rules and ML models.
- Never treats TSM or priority-score products (score x TSM percentile) as
  habitability evidence or probability.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from research.experiments.s2_2_primary_cv import DATASET_PATH
from research.phl_rule import PHLRuleConfig, evaluate_phl_rule
from research.utils import BASE_DIR, write_run_manifest


S2_2_PLANET_SCORES = BASE_DIR / "results" / "runs" / "s2_2_primary_cv" / "planet_mean_scores.csv"
OUT_DIR = BASE_DIR / "results" / "runs" / "s2_6_tsm_shortlist"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    log("Starting S2-6 secondary TSM shortlist observability analysis.")
    df = pd.read_csv(DATASET_PATH)
    scores_df = pd.read_csv(S2_2_PLANET_SCORES)
    merged = df.merge(scores_df, on="pl_name", how="inner", validate="one_to_one", suffixes=("", "_oof"))
    assert len(merged) == len(df)

    ra = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))
    rb = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))
    merged["rule_pass_A"] = ra["rule_pass"].to_numpy(dtype=int)
    merged["rule_pass_B"] = rb["rule_pass"].to_numpy(dtype=int)

    score_map = {
        "PHL_RuleA_HWC_Opt": "score_PHL_RuleA_HWC_Opt",
        "PHL_RuleB_Snapshot": "score_PHL_RuleB_Snapshot",
        "LR": "prob_cal_LR",
        "RF": "prob_cal_RF",
        "XGB": "prob_cal_XGB",
    }

    has_tsm = merged["has_tsm"].to_numpy() == 1
    tsm_vals = merged["calculated_tsm"].to_numpy(dtype=float)

    # 1. Shortlist coverage & TSM distribution + Spearman rank correlation
    shortlist_rows = []
    for label, mask_or_top in [
        ("RuleA_pass", merged["rule_pass_A"].to_numpy() == 1),
        ("RuleB_pass", merged["rule_pass_B"].to_numpy() == 1),
    ]:
        sub = merged[mask_or_top]
        sub_tsm = sub[sub["has_tsm"] == 1]
        sub_pos_tsm = sub_tsm[sub_tsm["p_habitable"] == 1]
        shortlist_rows.append(
            {
                "shortlist": label,
                "n_shortlist": int(len(sub)),
                "n_positives": int((sub["p_habitable"] == 1).sum()),
                "n_with_tsm": int(len(sub_tsm)),
                "tsm_coverage_pct": round(100.0 * len(sub_tsm) / max(1, len(sub)), 2),
                "n_pos_with_tsm": int(len(sub_pos_tsm)),
                "tsm_median_all": float(sub_tsm["calculated_tsm"].median()) if len(sub_tsm) else np.nan,
                "tsm_iqr_all": float(sub_tsm["calculated_tsm"].quantile(0.75) - sub_tsm["calculated_tsm"].quantile(0.25)) if len(sub_tsm) else np.nan,
                "tsm_median_pos": float(sub_pos_tsm["calculated_tsm"].median()) if len(sub_pos_tsm) else np.nan,
                "tsm_max_pos": float(sub_pos_tsm["calculated_tsm"].max()) if len(sub_pos_tsm) else np.nan,
            }
        )

    for m_name, col in score_map.items():
        top50_idx = np.argsort(-merged[col].to_numpy(dtype=float), kind="mergesort")[:50]
        sub = merged.iloc[top50_idx]
        sub_tsm = sub[sub["has_tsm"] == 1]
        sub_pos_tsm = sub_tsm[sub_tsm["p_habitable"] == 1]
        shortlist_rows.append(
            {
                "shortlist": f"{m_name}_Top50",
                "n_shortlist": 50,
                "n_positives": int((sub["p_habitable"] == 1).sum()),
                "n_with_tsm": int(len(sub_tsm)),
                "tsm_coverage_pct": round(100.0 * len(sub_tsm) / 50.0, 2),
                "n_pos_with_tsm": int(len(sub_pos_tsm)),
                "tsm_median_all": float(sub_tsm["calculated_tsm"].median()) if len(sub_tsm) else np.nan,
                "tsm_iqr_all": float(sub_tsm["calculated_tsm"].quantile(0.75) - sub_tsm["calculated_tsm"].quantile(0.25)) if len(sub_tsm) else np.nan,
                "tsm_median_pos": float(sub_pos_tsm["calculated_tsm"].median()) if len(sub_pos_tsm) else np.nan,
                "tsm_max_pos": float(sub_pos_tsm["calculated_tsm"].max()) if len(sub_pos_tsm) else np.nan,
            }
        )

    shortlist_df = pd.DataFrame(shortlist_rows)
    shortlist_df.to_csv(OUT_DIR / "shortlist_tsm_summary.csv", index=False)

    # 2. Spearman correlation between habitability-label score and calculated_tsm (among transiting planets)
    trans = merged[has_tsm].copy()
    trans["tsm_percentile"] = trans["calculated_tsm"].rank(pct=True, method="average")
    corr_rows = []
    for m_name, col in score_map.items():
        r_all, p_all = spearmanr(trans[col], trans["calculated_tsm"])
        t_pos = trans[trans["p_habitable"] == 1]
        r_pos, p_pos = spearmanr(t_pos[col], t_pos["calculated_tsm"])
        corr_rows.append(
            {
                "model": m_name,
                "spearman_r_transiting_all": float(r_all),
                "p_transiting_all": float(p_all),
                "spearman_r_transiting_pos": float(r_pos),
                "p_transiting_pos": float(p_pos),
            }
        )
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(OUT_DIR / "tsm_score_correlations.csv", index=False)

    # 3. Observability Priority Score (NOT a probability): score * tsm_percentile on transiting Top-50
    for m_name, col in score_map.items():
        trans[f"priority_{m_name}"] = trans[col] * trans["tsm_percentile"]

    top15_ruleb = set(trans.sort_values("priority_PHL_RuleB_Snapshot", ascending=False).head(15)["pl_name"])
    top15_xgb = set(trans.sort_values("priority_XGB", ascending=False).head(15)["pl_name"])
    top15_overlap = len(top15_ruleb & top15_xgb)

    top_priority = trans.sort_values("priority_PHL_RuleB_Snapshot", ascending=False).head(20)[
        [
            "pl_name",
            "hostname",
            "p_habitable",
            "calculated_tsm",
            "pl_tsm",
            "tsm_percentile",
            "score_PHL_RuleB_Snapshot",
            "prob_cal_XGB",
            "priority_PHL_RuleB_Snapshot",
            "priority_XGB",
        ]
    ]
    top_priority.to_csv(OUT_DIR / "top20_transiting_observability_priority.csv", index=False)
    log(f"Top-15 transiting observability-priority overlap (RuleB x TSM_pct vs XGB x TSM_pct): {top15_overlap}/15")

    rep_lines = [
        "# S2-6 Secondary TSM Shortlist Observability Report",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        "- **Command:** `.sr/bin/python -m research.experiments.s2_6_tsm_shortlist`",
        "- **Scope note:** `calculated_tsm` is strictly an atmospheric-observability metric for transiting planets (`2,710 / 3,465` total; `34 / 49` positives). Priority products (`score × TSM_percentile`) are **observability priority scores**, **NOT** probabilities of habitability.",
        "",
        "## 1. Shortlist TSM Coverage & Distribution",
        "",
        shortlist_df.round(3).to_string(index=False),
        "",
        "## 2. Spearman Rank Correlation (Score vs `calculated_tsm` Among Transiting Planets)",
        "",
        corr_df.round(4).to_string(index=False),
        "",
        f"## 3. Top-15 Transiting Observability-Priority Overlap (`RuleB × TSM_pct` vs `XGB × TSM_pct`): **{top15_overlap}/15**",
        "",
        top_priority.head(15).round(4).to_string(index=False),
        "",
    ]
    (OUT_DIR / "tsm_shortlist_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        OUT_DIR,
        run_id="s2_6_tsm_shortlist",
        task_id="S2-6",
        command=".sr/bin/python -m research.experiments.s2_6_tsm_shortlist",
        config={"tsm_coverage_total": int(has_tsm.sum()), "tsm_coverage_pos": int((has_tsm & (merged["p_habitable"] == 1)).sum())},
        seeds=[],
        input_paths=[DATASET_PATH, S2_2_PLANET_SCORES],
    )
    log("S2-6 complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
