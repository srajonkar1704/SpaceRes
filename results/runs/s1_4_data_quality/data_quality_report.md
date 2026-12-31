# S1-4 Data Quality, Limit Flags, Minimum Masses, and Uncertainty Audit

- **Generated (UTC):** 2026-12-24T09:45:43.099294+00:00
- **Git:** `experiments/final_touches` @ `6fb19e5` (dirty=True)
- **Command:** `.sr/bin/python research/audit/s1_4_data_quality.py`

## 1. Missingness & Zero Values in Matched NASA Subset (`N = 3,465`; 49 pos / 3,416 neg)

| Feature | All missing | All % | Pos (49) missing | Neg (3,416) missing | All == 0 | Pos == 0 | NASA `err1/err2`? |
|---|---:|---:|---:|---:|---:|---:|---|
| `pl_rade` | 31 | 0.89% | 0 | 31 | 0 | 0 | `True` |
| `pl_bmasse` | 20 | 0.58% | 0 | 20 | 0 | 0 | `True` |
| `pl_dens` | 66 | 1.9% | 2 | 64 | 0 | 0 | `True` |
| `pl_eqt` | 61 | 1.76% | 3 | 58 | 0 | 0 | `False` |
| `pl_insol` | 59 | 1.7% | 0 | 59 | 12 | 0 | `False` |
| `pl_orbsmax` | 13 | 0.38% | 0 | 13 | 0 | 0 | `True` |
| `pl_orbeccen` | 130 | 3.75% | 1 | 129 | 2259 | 17 | `True` |
| `st_teff` | 46 | 1.33% | 0 | 46 | 0 | 0 | `True` |
| `st_lum` | 49 | 1.41% | 0 | 49 | 0 | 0 | `True` |
| `st_met` | 97 | 2.8% | 6 | 91 | 117 | 0 | `True` |
| `st_mass` | 4 | 0.12% | 0 | 4 | 0 | 0 | `True` |
| `st_age` | 258 | 7.45% | 11 | 247 | 0 | 0 | `False` |

- **Critical finding for Stage 2 error resampling (`S2-5`):** Three modelling features — **`pl_eqt`, `pl_insol`, and `st_age`** — have **no error columns** in `ResDA/NASA_exoplanet_dataset.csv`.

## 2. Limit Flags (`pl_bmasselim`, `pl_radelim`, `pl_tsmlim`)

- `NASA_exoplanet_dataset.csv` (6,477 rows): `pl_bmasselim` = `{'0.0': 6208, '1.0': 225, 'nan': 31, '-1.0': 13}`; `pl_radelim` = `{'0.0': 6422, 'nan': 50, '-1.0': 5}`.
- Matched `PHL<->NASA` (3,465 rows): `pl_bmasselim` = `{'0.0': 3324, '1.0': 118, 'nan': 20, '-1.0': 3}`; `pl_radelim` = `{'0.0': 3433, 'nan': 31, '-1.0': 1}`.
- **49 matched positives:** `pl_bmasselim` = `{'0.0': 45, '1.0': 4}` (**4 upper-limit mass flags**: `K2-3 d` (matched_29=True), `Kepler-22 b` (matched_29=True), `Kepler-62 e` (matched_29=False), `Kepler-62 f` (matched_29=False)); `pl_radelim` = `{'0.0': 49}` (all 49 radii have `radelim == 0`).
- `tsm_validated_candidates.csv` (4,633 rows): `pl_tsmlim` = `{'0': 4633}`.

## 3. Minimum Masses (`M sin i`) vs. Estimated Masses

- In `PHL-EC.csv` (3,875 rows): **1148** rows have `P. Min Mass (EU)` populated (**18/55** positives; **1130/3,820** negatives). For all 18/18 positives with `P. Min Mass (EU)`, `P. Mass (EU)` equals `P. Min Mass (EU)`.
- Among the 49 matched positives: **15** have `P. Min Mass (EU)` in PHL-EC (all Radial Velocity; only **0** of those remain in `matched_data.csv`'s 29 transiting positives).
- **Mass provenance clues among 49 positives (`pos49_quality_details.csv`):** `{'No NASA mass err bars (likely mass-radius estimate)': 28, 'RV M*sin(i) (PHL Min Mass present)': 15, 'Measured/published mass with err bars': 6}`.
- **Hazard:** `ResDA/NASA_exoplanet_dataset.csv` does **not** include `pl_bmassprov` (e.g., `Mass` vs `Msini` vs `M-R relation`), so `pl_bmasse` silently mixes true masses, `M sin i` lower bounds, and mass-radius estimates (typically identifiable by missing `pl_bmasseerr1/2`).

## 4. Error-Bar Coverage (`all_3465` vs `pos_49`)

| Feature | `all_3465` sym | `all_3465` asym | `all_3465` no-err | `pos_49` sym | `pos_49` asym | `pos_49` no-err |
|---|---:|---:|---:|---:|---:|---:|
| `pl_rade` | 1239 | 1487 | 708 | 11 | 23 | 15 |
| `pl_bmasse` | 799 | 562 | 2084 | 12 | 9 | 28 |
| `pl_dens` | 308 | 362 | 2729 | 2 | 5 | 40 |
| `pl_orbper` | 2938 | 370 | 94 | 32 | 17 | 0 |
| `pl_orbsmax` | 1477 | 418 | 1557 | 16 | 29 | 4 |
| `pl_orbeccen` | 503 | 443 | 2389 | 10 | 16 | 22 |
| `st_teff` | 1890 | 1409 | 120 | 33 | 12 | 4 |
| `st_mass` | 1247 | 2061 | 153 | 21 | 20 | 8 |
| `st_rad` | 1708 | 1630 | 73 | 25 | 21 | 0 |
| `st_lum` | 186 | 1534 | 1690 | 1 | 39 | 9 |
| `st_met` | 1736 | 1394 | 238 | 30 | 13 | 0 |
| `sy_dist` | 1013 | 2367 | 83 | 22 | 27 | 0 |

- See `error_bar_coverage.csv` for full breakdown including `pos_29_matched` and `one_err_only`.
