# Prior SpaceRes Pipeline: What Was Done and Its Shortcomings

> **Purpose:** Plain-language summary of the existing SpaceRes data/modelling pipeline and every data-quality, matching, leakage, and experimental shortcoming identified during Stage 1 (`S1-1` through `S1-5`).
> **Sources:** `ResDA/04_tsm_analysis.R`, `notebook/01_baseline_model.ipynb`, `notebook/02_model_calibration.ipynb`, `experiments/final_test_evaluation.py`, `experiments/active_learning.py`, and audit runs `s1_1_inventory`–`s1_5_leakage_audit`.

---

## 1. What Was Done in the Existing Pipeline

1. **PHL catalogue ingestion (`data/raw/PHL-EC.csv`):**
   - Loaded a 2018-era PHL Exoplanet Catalog snapshot (3,875 planets; 55 labeled `P. Habitable = 1`, 3,820 labeled `0`; 2,906 unique host stars; 47 positive hosts).
2. **NASA query & TSM calculation (`ResDA/04_tsm_analysis.R`):**
   - Queried the live NASA Exoplanet Archive `pscomppars` table (`ResDA/NASA_exoplanet_dataset.csv`: 6,477 confirmed planets).
   - Computed Transmission Spectroscopy Metric (`calculated_tsm`) using Kempton et al. (2018) for confirmed **transiting** planets (`tran_flag == 1`) with complete radius, mass, stellar radius, equilibrium temperature, and J-band magnitude (`tsm_validated_candidates.csv`: 4,633 rows).
   - Matched NASA `pl_name` to PHL `P. Name` after lowercasing and removing spaces/hyphens → wrote `exoplanet_model_dataset.csv` (`3,465` rows, `49` positives, `hostname`, `p_habitable`, and 12 features; **dropped `pl_name`**).
3. **Composite matching (`notebook/01_baseline_model.ipynb`):**
   - Dropped rows missing any of the 12 features (`dropna`), then inner-merged `exoplanet_model_dataset.csv` with `tsm_validated_candidates.csv` on `hostname` + all 12 physical values → `matched_data.csv` (`2,587` rows, `29` positives, `1,921` hosts, `25` positive hosts).
4. **Baseline modelling & evaluation (`experiments/final_test_evaluation.py`, `notebook/01_baseline_model.ipynb`):**
   - Evaluated three Logistic Regression pipelines (`SimpleImputer(median)` → `StandardScaler` → `LogisticRegression(max_iter=3000, class_weight="balanced", random_state=42)`): `TSM-only` (1 feature), `Environmental-only` (12 features), and `Combined` (13 features).
   - Split `matched_data.csv` using the first fold of `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` (`development = 2,070` rows / `24` pos; `test = 517` rows / `5` pos).
   - Also ran 5-fold CV + nested 5×4 sigmoid calibration in `01_baseline_model.ipynb`.
5. **Active learning (`experiments/active_learning.py`):**
   - Ran 30 paired simulations on `development_data` (`2,070` rows) comparing Random vs. Uncertainty sampling (Environmental-only LR), acquiring 10 host systems per round up to 50 systems.

---

## 2. Shortcomings & Data-Analysis Findings

### A. Reproducibility & Code Hygiene Shortcomings
1. **Incomplete R lockfile (`S1-1`):** `ResDA/renv.lock` (`R 4.5.2`) locks only `renv` (`1.3.1`); `tidyverse`, `janitor`, `skimr`, and `naniar` are missing from the lockfile.
2. **Broken standalone R scripts (`S0-0`):** `ResDA/04_tsm_analysis.R` cannot run cleanly top-to-bottom (references undefined `additional_columns`, uses `comparison` before creating it, uses `data` without loading it, and merges `flag_data` twice). The NASA TAP query has no recorded retrieval date.
3. **Undocumented manual notebook step (`S0-0`):** `01_baseline_model.ipynb` cell 36 writes `notebook/data/matched_data.csv`, not `data/processed/matched_data.csv`.
4. **Saved-model leakage in notebook (`S1-5`):** `notebook/saved_models/*.joblib` (cell 25) were fitted on **all 2,587 rows** of `matched_data.csv` (including the 517-row test fold), whereas `results/final_evaluation/models/*.joblib` were fitted on `development_data` only.

### B. Raw PHL Catalogue Shortcomings (`S1-2`)
5. **Outdated 2018-era snapshot:** Max `P. Disc. Year` is 2018; benchmark post-2018 habitable-zone discoveries (`TOI-700 d/e`, `Teegarden's Star b/c`, `Kepler-1649 c`, `LP 890-9 c`, `Wolf 1069 b`) are absent.
6. **CSV column shift on 2 rows:** In `data/raw/PHL-EC.csv`, `WASP-47 d` and `WASP-47 e` have `TTV` shifted into `P. Disc. Year` and `2015.0` shifted into `Unnamed: 68`.
7. **Internal label anomalies:** `K2-3 d` has `P. Habitable = 1` with `P. Habitable Class = 'non-habitable'`; `Kepler-150 f` has `P. Habitable = 0` with `P. Habitable Class = 'psychroplanet'`.
8. **Snapshot-era vs. current PHL criteria:** Snapshot includes 13 positives with `P. Mass (EU) > 10` (up to `26.81 M⊕`), 5 positives outside `2600–7200 K` (`4` TRAPPIST-1 planets at `2550 K`, `KIC-5522786 b` at `8719 K`), and 11 unconfirmed (`P. Confirmed == 0`) planets. `st_lum` in NASA/processed CSVs is `log10(L/L_sun)`, whereas PHL `S. Luminosity (SU)` is linear `L/L_sun`.

### C. Matching & Sample-Selection Shortcomings (`S1-3`)
9. **Selection bias against Radial Velocity planets & 47% positive loss (55 → 49 → 29):**
   - 6 positives were absent from NASA's confirmed `pscomppars` snapshot (4 unconfirmed in PHL-EC).
   - 20 of 49 matched positives were lost in `exoplanet_model_dataset.csv` → `matched_data.csv`: **15** were excluded because `tsm_validated_candidates.csv` keeps only transiting planets (`tran_flag == 1`), dropping nearby RV positives like `Proxima Cen b`, `Ross 128 b`, `GJ 667 C c/e/f`, `GJ 273 b`, and `HD 40307 g`; **5** transiting positives (`K2-18 b`, `K2-72 e`, `K2-9 b`, `Kepler-62 e/f`) were dropped solely for missing 1–2 auxiliary features (`st_age`, `st_met`, `pl_dens`, `pl_orbeccen`). All 49 positives had 100% complete `pl_rade`, `pl_bmasse`, `pl_insol`, and `st_teff`.
10. **Dropping `pl_name` caused a row collision:** Removing `pl_name` in `04_tsm_analysis.R` forced an error-prone composite float join and collapsed two distinct `KIC 10001893` planets into identical rows (one dropped by `drop_duplicates()`).

### D. Measurement Quality & Uncertainty Shortcomings (`S1-4`)
11. **Missing error columns:** `pl_eqt`, `pl_insol`, and `st_age` have **no `err1`/`err2` columns** in `ResDA/NASA_exoplanet_dataset.csv`.
12. **Mixed mass provenance & upper limits:** `NASA_exoplanet_dataset.csv` omits `pl_bmassprov`, so `pl_bmasse` silently mixes true masses (only 6/49 positives have measured mass with error bars and no `Min Mass` flag), RV `M sin i` lower bounds (15/49 positives), upper limits (`pl_bmasselim = 1.0` on 4/49 positives: `K2-3 d`, `Kepler-22 b`, `Kepler-62 e/f`), and mass-radius estimates (28/49 positives lack `pl_bmasseerr1/2`).

### E. Scientific Framing, Leakage & Experimental Design Shortcomings (`S1-5`)
13. **Target circularity (the core scientific gap):** 7 of the 12 features (`pl_rade`, `pl_bmasse`, `pl_insol`, `st_teff`, `st_lum`, `pl_orbsmax`, `pl_orbeccen`) are direct inputs to PHL's deterministic criteria, and 2 (`pl_dens`, `pl_eqt`) are direct algebraic proxies. The original pipeline never compared ML against PHL's published deterministic rule.
14. **Previously inspected 517-row test split:** The `StratifiedGroupKFold(5, rs=42)` first fold (517 rows, **only 5 positives**) has already been evaluated and reported; it is **not untouched** and has very low statistical power.
15. **Active learning design flaws:**
    - Budgets were equal in **host systems** (50), **not** in planets revealed (`71.0` vs. `65.8` mean records), giving Uncertainty sampling ~8% more planet labels.
    - Reported cumulative positives (`9.07` vs. `4.77`) **included the starting pool** rather than separating newly discovered positives.
    - All 30 runs resampled the same 2,070-row `development_data`, so standard paired tests assuming independent datasets overstate significance; and it lacked `highest-score-first` and `rule-based` baselines.
16. **Multi-star host variants in `exoplanet_model_dataset.csv`:** 3 binary pairs (`WASP-94 A/B`, `HD 133131 A/B`, `HD 41004 A/B`) have separate `hostname` strings.
