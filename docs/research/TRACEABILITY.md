# SpaceRes Master Traceability Matrix

- **Generated (UTC):** 2026-12-31T14:07:02.090643+00:00
- **Generator Script:** `research/reporting/s3_1_generate_artifacts.py`
- **Git Commit:** `6fb19e5` (branch `experiments/final_touches`)

Every number, table, and figure in `docs/research/` traces directly to a script-generated artifact below.

## 1. Script-Generated Tables & Figures

| Artifact | Output File | Generating Script | Run Provenance / Config | Commit |
|---|---|---|---|---|
| Table 1 (Dataset Funnel) | `results/runs/s3_1_figures_tables/tables/table1_dataset_funnel.csv` | `research/audit/s1_1_inventory.py + research/build_dataset.py` | `results/runs/s2_1_dataset_build/run_metadata.json` | `6fb19e5` |
| Table 2 (Primary Benchmark) | `results/runs/s3_1_figures_tables/tables/table2_primary_benchmark.csv` | `research/experiments/s2_2_primary_cv.py` | `results/runs/s2_2_primary_cv/run_metadata.json` | `6fb19e5` |
| Table 2b (Primary Paired Tests) | `results/runs/s3_1_figures_tables/tables/table2b_primary_paired_tests.csv` | `research/experiments/s2_2_primary_cv.py` | `results/runs/s2_2_primary_cv/run_metadata.json` | `6fb19e5` |
| Table 3 (Feature-Group Ablations) | `results/runs/s3_1_figures_tables/tables/table3_ablations.csv` | `research/experiments/s2_3_ablations.py` | `results/runs/s2_3_ablations/run_metadata.json` | `6fb19e5` |
| Table 4 (Active Learning @ 250 Planets) | `results/runs/s3_1_figures_tables/tables/table4_active_learning_final.csv` | `research/experiments/s2_4_active_learning.py` | `results/runs/s2_4_active_learning/run_metadata.json` | `6fb19e5` |
| Table 4b (Active Learning Paired Tests) | `results/runs/s3_1_figures_tables/tables/table4b_active_learning_paired.csv` | `research/experiments/s2_4_active_learning.py` | `results/runs/s2_4_active_learning/run_metadata.json` | `6fb19e5` |
| Table 5a (Borderline & Missing Subsets) | `results/runs/s3_1_figures_tables/tables/table5a_subset_robustness.csv` | `research/experiments/s2_5_robustness.py` | `results/runs/s2_5_robustness/run_metadata.json` | `6fb19e5` |
| Table 5b (MC Error Resampling) | `results/runs/s3_1_figures_tables/tables/table5b_mc_error_resampling.csv` | `research/experiments/s2_5_robustness.py` | `results/runs/s2_5_robustness/run_metadata.json` | `6fb19e5` |
| Table 6 (TSM Shortlist Observability) | `results/runs/s3_1_figures_tables/tables/table6_tsm_shortlist.csv` | `research/experiments/s2_6_tsm_shortlist.py` | `results/runs/s2_6_tsm_shortlist/run_metadata.json` | `6fb19e5` |
| Table 7 (Temporal Evaluation HWC 2026-12-31) | `results/runs/s3_1_figures_tables/tables/table7_temporal_evaluation.csv` | `research/experiments/s2_7_temporal.py` | `results/runs/s2_7_temporal/run_metadata.json` | `6fb19e5` |
| Figure 1 (Primary AP Comparison) | `results/runs/s3_1_figures_tables/figures/fig1_primary_ap_comparison.png` | `research/experiments/s2_2_primary_cv.py` | `results/runs/s2_2_primary_cv/run_metadata.json` | `6fb19e5` |
| Figure 2 (Feature-Group Ablations) | `results/runs/s3_1_figures_tables/figures/fig2_ablation_ap.png` | `research/experiments/s2_3_ablations.py` | `results/runs/s2_3_ablations/run_metadata.json` | `6fb19e5` |
| Figure 3 (Active Learning Curves) | `results/runs/s3_1_figures_tables/figures/fig3_active_learning_curves.png` | `research/experiments/s2_4_active_learning.py` | `results/runs/s2_4_active_learning/run_metadata.json` | `6fb19e5` |
| Figure 4 (Error Resampling & Temporal Eval) | `results/runs/s3_1_figures_tables/figures/fig4_robustness_and_temporal.png` | `research/experiments/s2_5_robustness.py + s2_7_temporal.py` | `results/runs/s2_5_robustness/run_metadata.json + s2_7_temporal/run_metadata.json` | `6fb19e5` |

## 2. Claim-Level Traceability (Audit & Experimental Claims)

| Claim ID | Summary of Claim | Output File | Script | Config / Run Metadata | Commit |
|---|---|---|---|---|---|
| `C-01` | Raw PHL-EC.csv has 3,875 rows (55 pos), 2018-era snapshot, `WASP-47 d/e` col shift, `K2-3 d`/`Kepler-150 f` anomalies, `st_lum` confirmed `log10(L/L_sun)` | `results/runs/s1_2_phl_audit/phl_audit_report.md` | `research/audit/s1_2_phl_audit.py` | `results/runs/s1_2_phl_audit/run_metadata.json` | `6fb19e5` |
| `C-02` | Legacy matching dropped 55 → 49 → 29 positives (6 absent from NASA; 15 non-transiting RV excluded by TSM inner join; 5 missing auxiliary features) | `results/runs/s1_3_matching_trace/lost_positives_explained.md` | `research/audit/s1_3_matching_trace.py` | `results/runs/s1_3_matching_trace/run_metadata.json` | `6fb19e5` |
| `C-03` | `pl_eqt`, `pl_insol`, `st_age` lack NASA `err1/err2`; 28/49 pos lack mass error bars; 15/49 have PHL `Min Mass`; 4/49 have `pl_bmasselim=1` | `results/runs/s1_4_data_quality/data_quality_report.md` | `research/audit/s1_4_data_quality.py` | `results/runs/s1_4_data_quality/run_metadata.json` | `6fb19e5` |
| `C-04` | 7/12 features are direct PHL-rule inputs + 2 algebraic proxies; legacy 517-row test split is previously inspected; `notebook/saved_models/` fitted on full data | `results/runs/s1_5_leakage_audit/prior_pipeline_and_shortcomings.md` | `research/audit/s1_5_leakage_audit.py` | `results/runs/s1_5_leakage_audit/run_metadata.json` | `6fb19e5` |
| `C-05` | Legacy test eval, 5×4 calibration, and 30-run AL reproduced to `< 1.2e-16` with 0/39 existing files modified | `results/runs/s1_6_repro/repro_report.md` | `research/repro/s1_6_repro.py` | `results/runs/s1_6_repro/run_metadata.json` | `6fb19e5` |
| `C-06` | Audited Stage 2 dataset retains 3,465 rows (49 pos, 2,572 `group_id`s) with left-joined TSM (`2,710/3,465`); 9/9 unit tests pass | `results/runs/s2_1_dataset_build/dataset_build_report.md` | `research/build_dataset.py` | `results/runs/s2_1_dataset_build/run_metadata.json` | `6fb19e5` |
| `C-07` | Primary 10×5×4 nested CV: `RuleB` (`0.8407`) > `XGB` (`0.8169`) > `RF` (`0.7779`) > `RuleA` (`0.6807`) > `LR` (`0.4397`); pre-registered verdict `INCONCLUSIVE` (`p_holm >= 0.568` for RF/XGB) | `results/runs/s2_2_primary_cv/summary_report.md` | `research/experiments/s2_2_primary_cv.py` | `results/runs/s2_2_primary_cv/run_metadata.json` | `6fb19e5` |
| `C-08` | Ablations: `Non-Rule-Context-3` collapses (`0.0785–0.1441`); `Env-12+TSM` adds 0 (`ΔAP=+0.0004`); `Env-12+PHL_ESI` boosts LR (`0.8170`) & XGB (`0.9210`) via circularity | `results/runs/s2_3_ablations/ablation_report.md` | `research/experiments/s2_3_ablations.py` | `results/runs/s2_3_ablations/run_metadata.json` | `6fb19e5` |
| `C-09` | Equal 250-planet AL: `PHL_RuleB` (`37.63`) & `PHL_RuleA` (`37.60`) beat `HighestScore` (`36.77`, `p_holm=0.0078`) and vastly beat `Uncertainty` (`10.47`, `p_holm=0.0008`) & `Random` (`3.70`) | `results/runs/s2_4_active_learning/al_report.md` | `research/experiments/s2_4_active_learning.py` | `results/runs/s2_4_active_learning/run_metadata.json` | `6fb19e5` |
| `C-10` | Robustness: PHL rules beat ML on Non-Borderline (`0.914`) and Missing>=1 (`0.860–0.862`), have lower direct-error pos flip rates (`1.5–2.8%` vs `5.2–7.5%`), while flux-propagated errors yield `10.2–13.0%` flips | `results/runs/s2_5_robustness/robustness_report.md` | `research/experiments/s2_5_robustness.py` | `results/runs/s2_5_robustness/run_metadata.json` | `6fb19e5` |
| `C-11` | Secondary TSM: ~25% of `RuleA/B` passers lack TSM; habitability scores correlate negatively with TSM (`r = -0.10` to `-0.53`); `RuleB × TSM_pct` & `XGB × TSM_pct` share 13/15 top targets | `results/runs/s2_6_tsm_shortlist/tsm_shortlist_report.md` | `research/experiments/s2_6_tsm_shortlist.py` | `results/runs/s2_6_tsm_shortlist/run_metadata.json` | `6fb19e5` |
| `C-12` | Temporal HWC 2026-12-31 (`5,599` rows, `70` pos): on `2,126` newly added planets (`28` pos), `RuleA` (`0.9130`, `R@50=1.0`) & `RuleB` (`0.9058`, `P@20=1.0`) beat frozen `XGB` (`0.8753`), `RF` (`0.8707`), `LR` (`0.5064`) | `results/runs/s2_7_temporal/temporal_report.md` | `research/experiments/s2_7_temporal.py` | `results/runs/s2_7_temporal/run_metadata.json` | `6fb19e5` |
