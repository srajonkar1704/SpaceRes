# S1-1 Inventory, Checksums, and Environment Report

- **Generated (UTC):** 2026-12-24T08:05:54.708805+00:00
- **Git branch / commit:** `experiments/final_touches` @ `6fb19e5efaec6711de3cba981d8d0277e4c0f4b380a1a28e6b77277b8099be6c` (dirty=True)
- **Command:** `.sr/bin/python research/audit/s1_1_inventory.py`

## Datasets

| Path | Rows | Cols | Target | Label counts | Unique planets | Unique hosts | Pos hosts | SHA-256 (prefix) |
|---|---:|---:|---|---|---:|---:|---:|---|
| `data/raw/PHL-EC.csv` | 3875 | 69 | `P. Habitable` | `{"0": 3820, "1": 55}` | 3875 | 2906 | 47 | `6cdfd3f364c4` |
| `ResDA/NASA_exoplanet_dataset.csv` | 6477 | 46 | `` | `{}` | 6477 | 4868 |  | `6d9302e531d8` |
| `data/processed/tsm_validated_candidates.csv` | 4633 | 58 | `` | `{}` | 4633 | 3552 |  | `4cb387801882` |
| `data/processed/tsm_nasa_validation.csv` | 4633 | 5 | `` | `{}` |  |  |  | `e03a8d129847` |
| `data/processed/exoplanet_model_dataset.csv` | 3465 | 14 | `p_habitable` | `{"0": 3416, "1": 49}` |  | 2575 | 41 | `df20f18c1c8f` |
| `data/processed/matched_data.csv` | 2587 | 15 | `p_habitable` | `{"0": 2558, "1": 29}` |  | 1921 | 25 | `9fc870674640` |

- **Unnamed trailing columns detected:** `data/raw/PHL-EC.csv` (`Unnamed: 68`) (e.g., trailing comma in header).

## Python Environment (`.sr`)

- **Python version:** `3.14.4`
- **Platform:** `Linux-7.0.0-48-generic-x86_64-with-glibc2.43`
- **Installed packages:** 169

| Package | Version |
|---|---|
| `numpy` | `2.5.5` |
| `pandas` | `2.3.3` |
| `scipy` | `1.18.1` |
| `scikit-learn` | `1.10.0` |
| `imbalanced-learn` | `0.14.2` |
| `joblib` | `1.6.0` |
| `matplotlib` | `3.11.2` |
| `seaborn` | `0.13.2` |
| `PyYAML` | `6.0.5` |
| `pytest` | `9.2.0` |
| `tqdm` | `4.70.2` |
| `astropy` | `8.0.3` |
| `astroquery` | `0.4.12` |
| `uncertainties` | `3.2.3` |
| `jupyter` | `1.1.1` |
| `xgboost` | `NOT INSTALLED` |

## R Environment (`ResDA/renv.lock`)

- **R version:** `4.5.2`
- **Locked packages:** 1
- **Lockfile SHA-256:** `2aae51074b67baa9341e8ee853069ef62674409a667f7ba1f6af8ac30677e04a`

| Package | Version |
|---|---|
| `renv` | `1.3.1` |
| `tidyverse` | `NOT IN LOCKFILE` |
| `dplyr` | `NOT IN LOCKFILE` |
| `tidyr` | `NOT IN LOCKFILE` |
| `readr` | `NOT IN LOCKFILE` |
| `ggplot2` | `NOT IN LOCKFILE` |
| `janitor` | `NOT IN LOCKFILE` |
| `skimr` | `NOT IN LOCKFILE` |
| `naniar` | `NOT IN LOCKFILE` |

## Artifacts Indexed

- Total files hashed in `file_manifest.csv`: **39**
- Proposed minimal research requirements draft: `proposed_research_requirements.txt` (not installed).
- **Note on `xgboost`:** Not installed in `.sr`; requires explicit user approval before Stage 2 installation.
