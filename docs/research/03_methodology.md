# 3. Frozen Methodology

> **Frozen Specification:** [METHODOLOGY.md](../agent/METHODOLOGY.md) (frozen at Gate 1, `D-018`).

## 3.1 Published Deterministic PHL Rules (`S1-7`)

Both published variants use the Kopparapu et al. (2013, *ApJ* 765, 131; Erratum 2013, *ApJ* 770, 82) Optimistic Habitable Zone polynomial boundaries (Recent Venus inner edge to Early Mars outer edge), verified to `0.1%` median relative difference against `PHL-EC.csv`'s `S. Hab Zone Max (AU)`:
- **Rule A (`PHL_RuleA_HWC_Opt`, current HWC):** `pl_rade <= 2.5` $R_\oplus$ **OR** `pl_bmasse <= 10.0` $M_\oplus$, within Optimistic HZ, strict $T_{\text{eff}} \in [2600, 7200]\text{ K}$.
- **Rule B (`PHL_RuleB_Snapshot`, 2018 PHL-EC):** `pl_rade <= 2.5` $R_\oplus$ within Optimistic HZ, $T_{\text{eff}}$ clamped to $[2600, 7200]\text{ K}$.
- **Tie-breaking & missing inputs:** Missing core inputs rank last (`rule_score = 0.0`, no row drops); within-tier ranking uses zero-parameter log-flux HZ-midpoint distance $\Delta_{\text{HZ}}$.

## 3.2 Primary Benchmark & Ablations (`S2-2`, `S2-3`)

- **Models:** Logistic Regression (`LR`, balanced), Random Forest (`RF`, `balanced_subsample`), and XGBoost (`XGB`, `scale_pos_weight = n_neg / n_pos`), tuned via inner CV optimizing Average Precision (`AP`).
- **Validation:** `10` repeats × `5` outer folds × `4` inner folds of `StratifiedGroupKFold` grouped by `group_id` (`50` outer folds). Median imputation, scaling, grid search, and inner-OOF sigmoid calibration were fitted strictly inside outer training folds.
- **Inference & Decision Rule:** Host-system stratified block bootstrap (`B = 2,000`) CIs + Nadeau & Bengio (2003) corrected resampled t-tests (`df = 49`) with **Holm–Bonferroni** correction. `"ML adds something"` required beating **both** Rule A and Rule B with Holm `p < 0.05`, 95% CI `> 0`, and `ΔAP >= +0.03` (or `ΔR@50 >= +0.05`).
- **Ablations (`S2-3`):** `PHL-Core-7`, `Non-Rule-Context-3`, `No-Mass-11`, `Env-12+TSM`, and `Env-12+PHL_ESI` (explicitly labelled post-label circularity ablation).

## 3.3 Active Learning, Robustness, TSM & Temporal Protocols (`S2-4`–`S2-7`)

- **Active Learning (`S2-4`):** `30` shared-pool seeds (`201..230`, 20% initial pool), **equal 250-planet budgets** (`10 × 25` planets/round), comparing `Random`, `Uncertainty` (LR), `HighestScore` (LR), `PHL_RuleA`, and `PHL_RuleB` on **newly discovered positives** (excluding starting pool), tested via paired sign-flip permutation + Holm–Bonferroni.
- **Robustness (`S2-5`):** Pre-defined borderline (`N = 1,105`, `24` pos) and missing-feature (`N = 365`, `17` pos) subsets, plus `M = 200` Monte Carlo draws (split-normal for asymmetric errors, Gaussian for symmetric, `direct_errors_only` vs. `flux_propagated`).
- **TSM Shortlist (`S2-6`):** Spearman correlation and `score × TSM_percentile` observability priority on transiting candidates (`2,710/3,465`).
- **Temporal Evaluation (`S2-7`):** Dated HWC snapshot (`https://www.hpcf.upr.edu/~abel/phl/hwc/data/hwc.csv`, downloaded `2026-12-31`, `5,599` rows, `70` pos, `sha256: cc8a68b0181e...`), evaluating frozen 2018-trained ML models and PHL rules on **newly added post-2018 planets** separately from **previously existing planets with changed labels**.
