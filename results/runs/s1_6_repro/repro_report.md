# S1-6 Isolated Baseline Reproducibility Report

- **Generated (UTC):** 2026-12-24T10:02:32.529286+00:00
- **Command:** `.sr/bin/python research/repro/s1_6_repro.py`
- **Dataset:** `data/processed/matched_data.csv` (SHA-256: `9fc8706746402a0af549a947ec9a2e503e19e7803574d4a84d8248750b883b61`)
- **Existing-file integrity check (vs S1-1 39-file manifest):** **0 mismatches** (0 files overwritten).

## 1. Max Absolute Numerical Differences

- Test evaluation metrics (`results/final_evaluation/test_evaluation_metrics.csv`): **`1.110e-16`**
- Test Top-K results (`results/final_evaluation/test_top_k_results.csv`): **`0.000e+00`**
- Test predictions (`results/final_evaluation/test_predictions.csv`): **`1.110e-16`**
- Nested 5×4 OOF calibration (`notebook/calibration/calibration_results.csv`): **`8.500e-17`**
- Active learning paired diffs (`results/active_learning/paired_system_discovery_differences.csv`): **`0.000e+00`**

## 2. CV Metrics (vs `reports/experimental_results.md` §4)

             Model   OOF_AP  OOF_Brier  P@10     R@10  P@20     R@20  P@50     R@50  P@100  R@100
          TSM-only 0.013174   0.248073   0.0 0.000000  0.00 0.000000   0.0 0.000000   0.00    0.0
Environmental-only 0.448386   0.023363   0.2 0.068966  0.45 0.310345   0.5 0.862069   0.29    1.0
          Combined 0.454598   0.023256   0.2 0.068966  0.50 0.344828   0.5 0.862069   0.29    1.0

## 3. Active Learning Stats (vs `reports/experimental_results.md` §6)

- Mean paired diff: **4.3000** (SD **1.8782**, median **4.0**)
- Wilcoxon signed-rank: `W = 465.0`, `p = 7.835e-07`
- 95% bootstrap CI: `[3.6667, 4.9667]`
- Wins: Uncertainty **30**, Equal **0**, Random **0**

## 4. `ResDA/04_tsm_analysis.R` Static Non-Reproducibility Audit

1. Live NASA TAP query (`https://exoplanetarchive.ipac.caltech.edu/TAP/sync`) with **no retrieval date** recorded.
2. Line 211 references undefined `additional_columns`.
3. Line 498 references `comparison` before `comparison` is created at line 572.
4. Line 730 references `data` without loading `PHL-EC.csv` in that script.
5. Lines 338–355 merge `flag_data` twice, creating `tran_flag.x` and `tran_flag.y`.
