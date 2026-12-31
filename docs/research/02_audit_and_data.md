# 2. Stage 1 Audit & Audited Dataset Construction

> **Traceability:** Claims `C-01`–`C-06` in [TRACEABILITY.md](TRACEABILITY.md); `Table 1` (`results/runs/s3_1_figures_tables/tables/table1_dataset_funnel.csv`).

## 2.1 Raw Catalogue & Scale Audit (`S1-1`, `S1-2`)

- **PHL Snapshot (`data/raw/PHL-EC.csv`):** `3,875` rows (`55` positives, `3,820` negatives; `2,906` unique hosts, `47` positive hosts; SHA-256 prefix `6cdfd3f364c4`). Discovery-year distribution (`max P. Disc. Year = 2018`, `70` planets) and absence of post-2018 benchmarks (`TOI-700 d/e`, `Teegarden's Star b/c`, `Kepler-1649 c`) establish it as a **2018-era snapshot**.
- **Anomalies & Formatting Hazards:**
  - `WASP-47 d` and `WASP-47 e` have a CSV column shift (`TTV` in `P. Disc. Year`, `2015.0` in `Unnamed: 68`).
  - Two internal label anomalies: `K2-3 d` (`P. Habitable = 1`, `P. Habitable Class = 'non-habitable'`) and `Kepler-150 f` (`P. Habitable = 0`, `P. Habitable Class = 'psychroplanet'`).
  - `13` snapshot positives have `P. Mass (EU) > 10` (up to `26.81`), `5` have `S. Teff (K)` outside `[2600, 7200]` K (`4` TRAPPIST-1 planets at `2550 K` and `KIC-5522786 b` at `8719 K`), and `11` have `P. Confirmed = 0`.
- **`st_lum` Scale Verification:** Confirmed quantitatively that `st_lum` in `ResDA/NASA_exoplanet_dataset.csv` and both processed CSVs is **`log10(L / L_sun)`** (`r = 0.9489` vs. `log10(PHL S. Luminosity)`, `r = 0.9849` vs. `log10(Stefan–Boltzmann)`, median `|diff| = 0.0281 dex`), whereas PHL `S. Luminosity (SU)` is linear `L / L_sun`.

## 2.2 Lost-Positives Trace & Legacy Pipeline Shortcomings (`S1-3`–`S1-6`)

The legacy pipeline dropped **26 of 55** PHL positives (`55 → 49 → 29`; [lost_positives_explained.md](../../results/runs/s1_3_matching_trace/lost_positives_explained.md)):
1. **6 lost (`PHL-EC.csv` → `NASA_exoplanet_dataset.csv`):** `HD 283869 b`, `KOI-4427 b`, `Kapteyn b`, `tau Cet e` (`P. Confirmed = 0` in PHL-EC), plus `GJ 832 c` and `KIC-5522786 b` (absent from confirmed `pscomppars`).
2. **20 lost (`exoplanet_model_dataset.csv` → `matched_data.csv`):** **15** non-transiting Radial Velocity positives (including `Proxima Cen b`, `Ross 128 b`, `GJ 667 C c/e/f`, `HD 40307 g`) were excluded by inner-joining with transiting-only `tsm_validated_candidates.csv`, and **5** transiting positives (`K2-18 b`, `K2-72 e`, `K2-9 b`, `Kepler-62 e/f`) were dropped by complete-case `dropna` on auxiliary features (`st_age`, `st_met`, `pl_dens`, `pl_orbeccen`). All `49` positives had `0` missing values in `pl_rade`, `pl_bmasse`, `pl_insol`, and `st_teff`.
3. **Additional Legacy Shortcomings ([prior_pipeline_and_shortcomings.md](../../results/runs/s1_5_leakage_audit/prior_pipeline_and_shortcomings.md)):**
   - Dropping `pl_name` in `04_tsm_analysis.R` collapsed two distinct `KIC 10001893` negatives into identical rows.
   - `pl_eqt`, `pl_insol`, and `st_age` lack NASA `err1/err2` columns; `pl_bmasse` mixes true masses (6/49 pos with err bars and no `Min Mass` flag), `M sin i` lower bounds (15/49 pos), upper limits (`pl_bmasselim=1` on 4/49 pos), and M–R estimates (28/49 pos lack `pl_bmasseerr1/2`).
   - **7 of 12** environmental features are direct PHL-rule inputs (`pl_rade`, `pl_bmasse`, `pl_insol`, `st_teff`, `st_lum`, `pl_orbsmax`, `pl_orbeccen`) and **2** are algebraic proxies (`pl_dens`, `pl_eqt`).
   - The legacy 517-row test split (`5` positives) was previously inspected and `notebook/saved_models/` were fitted on all `2,587` rows; hence that split was retired.
   - Isolated reproduction (`S1-6`) verified all legacy test, 5×4 calibration, and 30-run active-learning outputs to `< 1.2e-16` with `0/39` existing files modified.

## 2.3 Stage 2 Audited Dataset (`S2-1`)

[build_dataset.py](../../research/build_dataset.py) produced `results/runs/s2_1_dataset_build/audited_dataset.csv` (`sha256: c8231e17a8c54574...`):
- **3,465 rows**, **49 positives** (`41` positive `group_id`s), **2,575 unique `hostname`s → 2,572 `group_id`s** (collapsing the `3` binary star pairs `WASP-94 A/B`, `HD 133131 A/B`, `HD 41004 A/B`).
- **TSM left-joined on `pl_name`:** `2,710/3,465` total (`34/49` positives), preserving all non-transiting RV and incomplete-auxiliary positives.
- **Unit tests (`research/tests/`):** `9/9` passed covering 4-tier matching, collision rejection, PHL rule boundaries, and group separation.
