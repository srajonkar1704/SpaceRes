# S1-5 Leakage & Prior-Inspection Audit Report

- **Generated (UTC):** 2026-12-24T09:55:52.513787+00:00
- **Git:** `experiments/final_touches` @ `6fb19e5` (dirty=True)
- **Command:** `.sr/bin/python research/audit/s1_5_leakage_audit.py`

## 1. Label-Defining Feature Circularity

The primary research question asks whether ML/active learning on `p_habitable` adds anything beyond PHL's published deterministic criteria. Consequently, **7 of the 12 environmental features** (`pl_rade`, `pl_bmasse`, `pl_insol`, `st_teff`, `st_lum`, `pl_orbsmax`, `pl_orbeccen`) are direct inputs to (or algebraically determine) PHL's habitable-zone and size/mass rules, and **2 more** (`pl_dens`, `pl_eqt`) are direct algebraic proxies. Only 3 (`st_mass`, `st_met`, `st_age`) are outside the PHL formula (with `st_mass` correlated with `st_teff`/`st_lum`).

- See `feature_circularity_classification.csv` for per-feature classification.
- **PHL-EC post-label columns (`P. HZD`, `P. HZC`, `P. HZA`, `P. HZI`, `P. ESI`, `P. Zone Class`, `P. Mass Class`, `P. Composition Class`, `P. Habitable Class`)** are **excluded** from standard ML predictors (except `P. ESI` / Earth Similarity only as an explicit, labelled ablation in `S2-3` if approved).

## 2. Preprocessing & Calibration Inside/Outside Folds (Code Audit)

| Artifact | Splitting | Preprocessing / Calibration | Leakage Finding |
|---|---|---|---|
| `experiments/final_test_evaluation.py` | `StratifiedGroupKFold(5, rs=42)` first fold (`dev=2070`, `test=517`) | `Pipeline(SimpleImputer -> StandardScaler -> LogisticRegression)` fitted on `X_train` only | **No preprocessing leakage** in pipeline, **but** the 517-row test split is now **previously inspected** (see §4). |
| `experiments/active_learning.py` | Same `dev=2070` / `test=517`; 30 seeds on `dev` | Pipeline refitted inside each AL round on labeled pool only | **No preprocessing leakage** and test set excluded, **but** all 30 simulations reuse the same 2,070-row `dev` pool (non-independent samples) and budget is equal in *systems* (71.0 vs 65.8 planets). |
| `notebook/01_baseline_model.ipynb` | Cells 11–16 (`GroupShuffleSplit`); cells 28–32 (nested 5×4 `StratifiedGroupKFold` sigmoid calibration) | Nested calibration fits calibrator on inner OOF scores only (no fold leakage); **HOWEVER, cell 25 fits `notebook/saved_models/*.joblib` on ALL 2,587 rows** | **Hazard:** `notebook/saved_models/*.joblib` were trained on 100% of `matched_data.csv` (including the 517-row test fold), whereas `results/final_evaluation/models/*.joblib` were trained on `dev` only. |
| `notebook/02_model_calibration.ipynb` | Nested `GroupShuffleSplit(0.2, rs=42)` then `rs=21` on `exoplanet_model_dataset.csv` | Pipeline fitted on `X_train_sub` only | No preprocessing leakage; uses unweighted LR on `exoplanet_model_dataset.csv` (3,465 rows), not `matched_data.csv`. |

## 3. Group Separation, Multi-Star Variants & Duplicates

- **Exact `hostname` overlap** in existing 517-row split: **0**.
- **Binary / multi-star base-system overlap** (`hostname` stripped of trailing `A`/`B`/`C`/`AB`/`BC`): **0** (`[]`). In `matched_data.csv` and `exoplanet_model_dataset.csv`, multi-star components (e.g. `GJ 667 C` vs `GJ 667`, `HAT-P-1` / `WASP-8` / `Kepler-13` binary labels) appear in `*_multistar_host_variants.csv`; Stage 2 should normalize binary/multi-star component suffixes when building `group_id` if any share a physical system.
- **Positives per fold (`StratifiedGroupKFold(5, rs=42)`):** see `stratified_group_5fold_pos_counts.csv` (min positives per fold: `5` in `matched_data`, `9` in `exoplanet_model_dataset`).
- **Duplicates:** `matched_data.csv` has **0** exact duplicate rows and **0** feature-identical rows; `exoplanet_model_dataset.csv` has **1** exact duplicate row (`KIC 10001893` negative pair caused by dropping `pl_name`, flagged in `S1-3`).

## 4. Prior Inspection of the Existing 517-Row Test Split

- The `StratifiedGroupKFold(5, shuffle=True, random_state=42)` first fold (`N = 517`, `5` positives in hosts `['Kepler-1090', 'Kepler-1410', 'Kepler-440', 'Kepler-443', 'LHS 1140']`) has already been evaluated, saved to `results/final_evaluation/test_predictions.csv`, and reported in `reports/experimental_results.md`.
- **Rule for Stage 2 & 3:** This 517-row split is **previously inspected** and **must NOT be presented as an untouched held-out test set** in the paper. Stage 2 will use host-star grouped, repeated nested cross-validation across the full audited dataset instead.
