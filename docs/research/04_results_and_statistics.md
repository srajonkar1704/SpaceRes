# 4. Experimental Results & Statistical Analysis

> **Traceability:** All numbers match `results/runs/s3_1_figures_tables/tables/*.csv` and [TRACEABILITY.md](TRACEABILITY.md).

## 4.1 Primary Benchmark (`S2-2`, `Table 2` & `Figure 1`)

![Primary AP Comparison](../../results/runs/s3_1_figures_tables/figures/fig1_primary_ap_comparison.png)

| Model / Rule | Fold AP (Mean ± SD) | Pooled OOF AP | Pooled ROC-AUC | Pooled P@50 | Pooled R@50 | Calibrated Brier |
|---|---:|---:|---:|---:|---:|---:|
| **`PHL_RuleB_Snapshot`** | **0.8451 ± 0.1113** | **0.8407** | 0.9891 | **0.80** | **0.8163** | 0.0413 *(uncal)* |
| **`XGB`** | 0.8103 ± 0.1308 | 0.8169 | **0.9968** | 0.72 | 0.7347 | **0.0053** |
| **`RF`** | 0.7978 ± 0.1193 | 0.7779 | 0.9964 | 0.68 | 0.6939 | 0.0057 |
| **`PHL_RuleA_HWC_Opt`** | 0.7043 ± 0.1331 | 0.6807 | 0.9858 | 0.72 | 0.7347 | 0.0440 *(uncal)* |
| **`LR`** | 0.4490 ± 0.1153 | 0.4397 | 0.9548 | 0.52 | 0.5306 | 0.0103 |
| `PHL_Rule_Cons` | 0.3522 ± 0.1088 | 0.3375 | 0.9663 | 0.24 | 0.2449 | 0.0424 *(uncal)* |

- **Paired tests (`table2b_primary_paired_tests.csv`):** `LR` is significantly worse than both `RuleA` (`ΔAP = -0.2410`, `p_holm = 0.0178`) and `RuleB` (`ΔAP = -0.4010`, `p_holm < 0.0001`). Neither `RF` nor `XGB` significantly outperforms `RuleA` (`p_holm = 0.6467`, `0.5680`) or `RuleB` (`ΔAP = -0.0628`, `-0.0238`; `p_holm = 0.9418`). Because `XGB` vs `RuleB` has 95% host-bootstrap CI `[-0.1002, +0.0654]` (upper bound `>= +0.05`), the pre-registered verdict is **`INCONCLUSIVE`**.

## 4.2 Feature-Group Ablations (`S2-3`, `Table 3` & `Figure 2`)

![Feature-Group Ablations](../../results/runs/s3_1_figures_tables/figures/fig2_ablation_ap.png)

- **`Non-Rule-Context-3` (`st_mass, st_met, st_age`):** Collapses to pooled AP `0.1441` (LR), `0.0785` (RF), `0.0808` (XGB) — `p_holm = 0.0000` vs. `RuleB` and `p_holm <= 0.0037` vs. `Env-12`.
- **`PHL-Core-7` & `No-Mass-11`:** Dropping auxiliary/noisy features lifts `XGB` to `0.8897` (`PHL-Core-7`) and `0.8489` (`No-Mass-11`), yet neither significantly beats `RuleB` (`p_holm = 1.0`).
- **`Env-12+TSM`:** Adds zero predictive value (`XGB` `0.8174` vs. `0.8169`, `ΔAP = +0.0004`, `p_holm = 1.0`).
- **`Env-12+PHL_ESI` (post-label circularity):** Lifts `LR` to `0.8170` (`+0.3773`, `p_holm = 0.0` vs. `Env-12`) and `XGB` to `0.9210`, still not significant over `RuleB` (`p_holm = 1.0`).

## 4.3 Active Learning at Equal 250-Planet Budgets (`S2-4`, `Table 4` & `Figure 3`)

![Active Learning Curves](../../results/runs/s3_1_figures_tables/figures/fig3_active_learning_curves.png)

- **Newly discovered positives at 250 planets (excluding `9.83` initial positives):** `PHL_RuleB` **37.63 ± 0.72**, `PHL_RuleA` **37.60 ± 0.72**, `HighestScore` **36.77 ± 1.22**, `Uncertainty` **10.47 ± 2.78**, `Random` **3.70 ± 1.49**.
- **Paired comparisons (`table4b_active_learning_paired.csv`):** `Uncertainty` beats `Random` (`+6.77`, `p_holm = 0.0008`), **but loses `0/30` runs** to `HighestScore` (`-26.30`, `p_holm = 0.0008`) and `PHL_RuleA/B` (`-27.13`/`-27.17`, `p_holm = 0.0008`). `PHL_RuleA/B` also beat `HighestScore` (`+0.83`/`+0.87`, `p_holm = 0.0078`).

## 4.4 Robustness, TSM Shortlist & Temporal Evaluation (`S2-5`–`S2-7`, `Tables 5–7` & `Figure 4`)

![Robustness and Temporal Evaluation](../../results/runs/s3_1_figures_tables/figures/fig4_robustness_and_temporal.png)

- **Subsets (`S2-5`, `table5a`):** On `Non-Borderline` (`2,360`, `25` pos), `RuleA/B` (`0.9143/0.9145`) beat ML (`0.4810–0.8697`). On `Missing >= 1` (`365`, `17` pos), `RuleA/B` (`0.8618/0.8597`) beat ML (`0.4180–0.8016`). On `Borderline` (`1,105`, `24` pos), `XGB` (`0.7833`) ties `RuleB` (`0.7828`) and beats `RuleA` (`0.5454`).
- **Error Resampling (`S2-5`, `M=200`, `table5b`):** Under direct catalogue errors, PHL rules have lower positive flip rates (`1.51%`/`2.77%`) than ML (`5.16%–7.48%`); under flux-propagated errors, positive flip rates rise to `10.17%–12.97%` across all models.
- **TSM Shortlist (`S2-6`, `table6`):** `~25%` of `RuleA/B` passers lack TSM. Across `2,710` transiting planets, habitability scores correlate negatively with `calculated_tsm` (`Spearman r = -0.103` to `-0.529`). `RuleB × TSM_pct` and `XGB × TSM_pct` share `13/15` top transiting targets.
- **Temporal HWC 2026-12-31 (`S2-7`, `table7`):** On **`2,126` newly added post-2018 planets (`28` pos)**, both deterministic rules beat all frozen 2018-trained ML models: `RuleA` **`0.9130`** (`R@50 = 1.0000`) and `RuleB` **`0.9058`** (`P@20 = 1.00`) vs. `XGB` `0.8753`, `RF` `0.8707`, `LR` `0.5064`. On `3,473` previously existing planets (`42` pos, `12` label changes: `2` gained `0→1`, `10` lost `1→0`), `RuleB` scored `0.9945` vs. `XGB` `0.9511`.
