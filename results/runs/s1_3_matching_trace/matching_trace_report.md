# S1-3 Matching Pipeline & Lost-Positives Trace Report

- **Generated (UTC):** 2026-12-24T08:37:16.361293+00:00
- **Git:** `experiments/final_touches` @ `6fb19e5` (dirty=True)
- **Command:** `.sr/bin/python research/audit/s1_3_matching_trace.py`

## 1. Funnel Summary

| Stage | Total rows | Positives (`p_habitable=1`) | Negatives (`0`) | Notes |
|---|---:|---:|---:|---|
| Raw `PHL-EC.csv` | 3875 | 55 | 3820 | 2,906 hosts, 47 pos hosts |
| Normalized-name match in `NASA_exoplanet_dataset.csv` | 3465 | 49 | 3416 | Exact: 3433; norm-only: 32 |
| `exoplanet_model_dataset.csv` | 3465 | 49 | 3416 | **No `pl_name` column** (reconciled 49/49 pos via composite key) |
| `model_complete` (all 12 features non-null, dedup) | 3100 | 32 | 3068 | Drops complete-case incomplete rows |
| `matched_data.csv` (inner merge w/ `tsm_complete`) | 2587 | 29 | 2558 | Reconciled 29/29 pos via composite key |

- **Reconciliation check (55 = 49 + 6; 49 = 29 + 20):** `{'RETAINED': 29, 'MODEL_TO_MATCHED': 20, 'PHL_TO_NASA': 6}`
- **Notebook inner-merge reproduction:** `repro_merge=2587` rows (`pos=29`) vs `matched_data.csv=2587` rows (`pos=29`).
- **Duplicates:** `phl_norm=0`, `nasa_norm=0`, `tsm_norm=0`, `model_exact_rows=2`, `model_match_cols=2`, `matched_match_cols=0`.

## 2. Six Positives Lost: `PHL-EC.csv` → `NASA_exoplanet_dataset.csv`

| PHL Name | Host | Kepler Alias | KOI Alias | `P. Confirmed` | Method | Reason |
|---|---|---|---|---:|---|---|
| `GJ 832 c` | `GJ 832` | `` | `` | 1 | Radial Velocity | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv |
| `HD 283869 b` | `HD 283869` | `` | `` | 0 | Primary Transit | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv (P. Confirmed == 0 in PHL-EC) |
| `KIC-5522786 b` | `KIC-5522786` | `KIC-5522786 b` | `` | 1 | Primary Transit | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv |
| `KOI-4427 b` | `KOI-4427` | `` | `` | 0 | transit | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv (P. Confirmed == 0 in PHL-EC) |
| `Kapteyn b` | `Kapteyn` | `` | `` | 0 | Radial Velocity | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv (P. Confirmed == 0 in PHL-EC) |
| `tau Cet e` | `tau Cet` | `` | `` | 0 | radial velocity | no normalized P. Name match in ResDA/NASA_exoplanet_dataset.csv (P. Confirmed == 0 in PHL-EC) |

- Alias rescue from PHL `P. Name Kepler` / `P. Name KOI`: pos Kepler=0, pos KOI=0, neg Kepler=0, neg KOI=0.
- Fuzzy/host candidate rows inspected in `missing_6_alias_candidates.csv`: **6** rows.

## 3. Twenty Positives Lost: `exoplanet_model_dataset.csv` → `matched_data.csv`

| PHL Name | NASA `pl_name` | In TSM CSV | Missing count (of 12) | Missing features |
|---|---|---|---:|---|
| `GJ 163 c` | `GJ 163 c` | `False` | 0 | `` |
| `GJ 180 b` | `GJ 180 b` | `False` | 2 | `st_met;st_age` |
| `GJ 180 c` | `GJ 180 c` | `False` | 2 | `st_met;st_age` |
| `GJ 273 b` | `GJ 273 b` | `False` | 1 | `st_age` |
| `GJ 3293 d` | `GJ 3293 d` | `False` | 1 | `st_age` |
| `GJ 3323 b` | `GJ 3323 b` | `False` | 1 | `st_age` |
| `GJ 422 b` | `GJ 422 b` | `False` | 2 | `st_met;st_age` |
| `GJ 667 C c` | `GJ 667 C c` | `False` | 1 | `pl_eqt` |
| `GJ 667 C e` | `GJ 667 C e` | `False` | 1 | `pl_eqt` |
| `GJ 667 C f` | `GJ 667 C f` | `False` | 1 | `pl_eqt` |
| `GJ 682 c` | `GJ 682 c` | `False` | 2 | `st_met;st_age` |
| `HD 40307 g` | `HD 40307 g` | `False` | 0 | `` |
| `K2-18 b` | `K2-18 b` | `True` | 1 | `st_age` |
| `K2-72 e` | `K2-72 e` | `True` | 2 | `st_met;st_age` |
| `K2-9 b` | `K2-9 b` | `True` | 1 | `pl_orbeccen` |
| `Kepler-62 e` | `Kepler-62 e` | `True` | 1 | `pl_dens` |
| `Kepler-62 f` | `Kepler-62 f` | `True` | 1 | `pl_dens` |
| `Proxima Cen b` | `Proxima Cen b` | `False` | 2 | `st_met;st_age` |
| `Ross 128 b` | `Ross 128 b` | `False` | 0 | `` |
| `Wolf 1061 c` | `Wolf 1061 c` | `False` | 1 | `st_age` |

## 4. Exploratory Lead Verification (49 Positives in `exoplanet_model_dataset.csv`)

| Feature | Missing (of 49 pos) | Missing (of 3,416 neg) |
|---|---:|---:|
| `pl_rade` | 0 | 31 |
| `pl_bmasse` | 0 | 20 |
| `pl_dens` | 2 | 64 |
| `pl_eqt` | 3 | 58 |
| `pl_insol` | 0 | 59 |
| `pl_orbsmax` | 0 | 13 |
| `pl_orbeccen` | 1 | 129 |
| `st_teff` | 0 | 46 |
| `st_lum` | 0 | 49 |
| `st_met` | 6 | 91 |
| `st_mass` | 0 | 4 |
| `st_age` | 11 | 247 |

- **Exploratory lead verdict:** All 49 positives have non-missing `pl_rade`, `pl_bmasse`, `pl_insol`, and `st_teff`? **`True`** (`{'pl_rade': 0, 'pl_bmasse': 0, 'pl_insol': 0, 'st_teff': 0}`).
- Notice that dropping rows for `matched_data.csv` came **both** from incomplete 12-feature rows (e.g., `pl_orbeccen`, `st_age`, `st_lum`, `st_met`, `pl_eqt`) **and** from non-transiting / incomplete-TSM rows (`in_tsm_norm == False`).

## 5. False-Match & Collision Audit

- Normalized pairs checked: **3465**
- Host-name normalized mismatch (`S. Name != hostname`): **9** (`check_host_name_mismatch.csv`)
- Orbital period relative difference > 5%: **92** (`check_period_mismatch_gt5pct.csv`)
- Radius ratio outside `[0.5, 2.0]`: **16** (`check_rade_ratio_outside_0p5_2.csv`)
- Retained positives verified in `matched_data.csv`: **29**.
