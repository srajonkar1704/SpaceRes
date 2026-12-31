# Why 26 PHL Positives Were Dropped (55 → 49 → 29)

> **Source data:** `data/raw/PHL-EC.csv` (55 positives), `ResDA/NASA_exoplanet_dataset.csv`, `data/processed/exoplanet_model_dataset.csv` (49 positives), `data/processed/tsm_validated_candidates.csv`, and `data/processed/matched_data.csv` (29 positives).
> **Generated for:** `S1-3` (`results/runs/s1_3_matching_trace/positives_55_trace.csv`).

## Overview: Two Separate Bottlenecks

Out of **55** planets labeled `P. Habitable = 1` in `data/raw/PHL-EC.csv`, **26** were dropped before modelling in `data/processed/matched_data.csv`, leaving **29** positives:

| Stage | Positives Remaining | Positives Dropped | Primary Cause |
|---|---:|---:|---|
| 1. Raw `PHL-EC.csv` | 55 | — | Starting catalogue |
| 2. `PHL-EC.csv` → `exoplanet_model_dataset.csv` | 49 | **6** | Not present in NASA `pscomppars` confirmed-planet snapshot (mostly unconfirmed in PHL-EC) |
| 3. `exoplanet_model_dataset.csv` → `matched_data.csv` | 29 | **20** | Inner join with transiting-only `tsm_validated_candidates.csv` **plus** complete-case filtering on all 12 features (`dropna`) |

Crucially, **none** of the 20 drops in Stage 3 happened because the core habitability inputs (`pl_rade`, `pl_bmasse`, `pl_insol`, `st_teff`) were missing — all 49 positives in `exoplanet_model_dataset.csv` have 100% complete values for those four variables.

---

## Part 1: 6 Positives Lost Between `PHL-EC.csv` and `NASA_exoplanet_dataset.csv`

`ResDA/04_tsm_analysis.R` matched `PHL-EC.csv` (`P. Name`) against NASA's `pscomppars` table (`pl_name`) after lowercasing and removing spaces and hyphens. Six positives had no match in `ResDA/NASA_exoplanet_dataset.csv` (nor via `P. Name Kepler` or `P. Name KOI`):

| PHL Name | `P. Confirmed` in PHL-EC | Discovery Method | Why Dropped |
|---|---:|---|---|
| `HD 283869 b` | 0 | Primary Transit | Unconfirmed candidate in PHL-EC (`P. Confirmed = 0`); `pscomppars` only contains confirmed planets. |
| `KOI-4427 b` | 0 | transit | Unconfirmed candidate in PHL-EC (`P. Confirmed = 0`); absent from `pscomppars`. *(Warning: a naive numeric search hits `TOI-4427 b`, a completely different TESS gas giant.)* |
| `Kapteyn b` | 0 | Radial Velocity | Unconfirmed/disputed candidate in PHL-EC (`P. Confirmed = 0`); absent from `pscomppars`. |
| `tau Cet e` | 0 | radial velocity | Unconfirmed candidate in PHL-EC (`P. Confirmed = 0`); absent from `pscomppars`. |
| `GJ 832 c` | 1 | Radial Velocity | Marked confirmed in 2018 PHL-EC, but absent from the newer `ResDA/NASA_exoplanet_dataset.csv` `pscomppars` snapshot (later retracted/refuted in literature). |
| `KIC-5522786 b` | 1 | Primary Transit | Marked confirmed in 2018 PHL-EC, but absent from `ResDA/NASA_exoplanet_dataset.csv` `pscomppars` snapshot. |

---

## Part 2: 20 Positives Lost Between `exoplanet_model_dataset.csv` and `matched_data.csv`

In `notebook/01_baseline_model.ipynb` (cell 6), two strict filters were applied simultaneously:
1. **Complete-case filter (`dropna(subset=match_cols)`):** Dropped any planet missing **even one** of the 12 environmental features (often auxiliary stellar/orbital parameters like `st_age`, `st_met`, `pl_dens`, `pl_orbeccen`, or `pl_eqt`).
2. **Inner join with `tsm_validated_candidates.csv`:** In `ResDA/04_tsm_analysis.R`, `tsm_validated_candidates.csv` only kept planets with **`tran_flag == 1`** (transiting planets) and complete TSM inputs (`pl_rade`, `pl_bmasse`, `st_rad`, `pl_eqt`, `sy_jmag`). Requiring an inner join with this file **systematically excluded non-transiting Radial Velocity (RV) planets**, even though RV planets have `p_habitable` labels and environmental features.

### Group A — Dropped SOLELY by the TSM / Transiting Filter (3 positives)
All 12 environmental features were **100% complete** in `exoplanet_model_dataset.csv`, yet these planets were dropped because they are Radial Velocity discoveries (`tran_flag == 0`) and thus absent from `tsm_validated_candidates.csv`:

| Planet | Discovery Method | Missing of 12 Features | Why Dropped |
|---|---|---|---|
| `GJ 163 c` | Radial Velocity | None (0/12) | Non-transiting RV planet; excluded from `tsm_validated_candidates.csv`. |
| `HD 40307 g` | Radial Velocity | None (0/12) | Non-transiting RV planet; excluded from `tsm_validated_candidates.csv`. |
| `Ross 128 b` | radial velocity | None (0/12) | Non-transiting RV planet; excluded from `tsm_validated_candidates.csv`. |

### Group B — Dropped SOLELY by Complete-Case Feature Filtering (5 positives)
These are transiting planets that **were present** in `tsm_validated_candidates.csv`, but were dropped by `dropna(subset=match_cols)` due to 1–2 missing auxiliary features:

| Planet | Discovery Method | In TSM CSV? | Missing Feature(s) | Why Dropped |
|---|---|---|---|---|
| `K2-18 b` | Transit | Yes | `st_age` | Missing stellar age only. |
| `K2-72 e` | Transit | Yes | `st_met`, `st_age` | Missing stellar metallicity and stellar age. |
| `K2-9 b` | Transit | Yes | `pl_orbeccen` | Missing orbital eccentricity only. |
| `Kepler-62 e` | Primary Transit | Yes | `pl_dens` | Missing planetary density only. |
| `Kepler-62 f` | Primary Transit | Yes | `pl_dens` | Missing planetary density only. |

### Group C — Failed BOTH Filters: Non-Transiting RV + Missing Auxiliary Features (12 positives)
These planets are all Radial Velocity discoveries absent from `tsm_validated_candidates.csv` **and** missing 1–2 auxiliary features in `exoplanet_model_dataset.csv`:

| Planet | Discovery Method | In TSM CSV? | Missing Feature(s) of 12 | Additional Note |
|---|---|---|---|---|
| `GJ 180 b` | Radial Velocity | No | `st_met`, `st_age` | Non-transiting RV + missing stellar metallicity & age |
| `GJ 180 c` | Radial Velocity | No | `st_met`, `st_age` | Non-transiting RV + missing stellar metallicity & age |
| `GJ 273 b` | Radial Velocity | No | `st_age` | Non-transiting RV + missing stellar age |
| `GJ 3293 d` | Radial Velocity | No | `st_age` | Non-transiting RV + missing stellar age |
| `GJ 3323 b` | Radial Velocity | No | `st_age` | Non-transiting RV + missing stellar age |
| `GJ 422 b` | Radial Velocity | No | `st_met`, `st_age` | Non-transiting RV + missing stellar metallicity & age |
| `GJ 667 C c` | Radial Velocity | No | `pl_eqt` | Non-transiting RV + missing `pl_eqt` (and `st_rad` in NASA) |
| `GJ 667 C e` | Radial Velocity | No | `pl_eqt` | Non-transiting RV + missing `pl_eqt` (and `st_rad` in NASA) |
| `GJ 667 C f` | Radial Velocity | No | `pl_eqt` | Non-transiting RV + missing `pl_eqt` (and `st_rad` in NASA) |
| `GJ 682 c` | Radial Velocity | No | `st_met`, `st_age` | Non-transiting RV + missing stellar metallicity & age |
| `Proxima Cen b` | Radial Velocity | No | `st_met`, `st_age` | Non-transiting RV + missing stellar metallicity & age |
| `Wolf 1061 c` | Radial Velocity | No | `st_age` | Non-transiting RV + missing stellar age |

---

## Implications for Stage 2

1. **Decouple TSM from sample selection:** TSM is only defined for transiting planets (`tran_flag == 1`). Inner-joining on `tsm_validated_candidates.csv` eliminated **15** non-transiting RV positives (including `Proxima Cen b` and `Ross 128 b`), introducing a strong observational-method bias. In Stage 2, TSM should be attached via a **left join on `pl_name`** and analysed separately on the transiting shortlist (`S2-6`).
2. **Do not drop incomplete auxiliary rows before CV:** Dropping rows missing `st_age`, `st_met`, `pl_dens`, or `pl_orbeccen` eliminated transiting positives like `K2-18 b`, `Kepler-62 e`, and `Kepler-62 f`. Imputation inside training folds preserves them cleanly.
3. **Preserve `pl_name`:** Keeping `pl_name` prevents row collisions (such as the two `KIC 10001893` negatives) and allows direct, auditable tracing.
