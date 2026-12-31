# S1-2 PHL Catalogue Audit Report

- **Generated (UTC):** 2026-12-24T08:27:32.619792+00:00
- **Git:** `experiments/final_touches` @ `6fb19e5` (dirty=True)
- **Command:** `.sr/bin/python research/audit/s1_2_phl_audit.py`
- **Input `PHL-EC.csv` SHA-256:** `6cdfd3f364c4f24d2634febdb7585d7b67aece5f1c32f4ae4764e517689608e8`

## 1. Schema & Target Coding

- Rows × cols: **3875 × 69** (`Unnamed: 68` non-null count = `2` — **CSV column shift** on `WASP-47 d` and `WASP-47 e`, where `TTV` landed in `P. Disc. Year` and `2015.0` landed in `Unnamed: 68`; see `csv_column_shift_rows.csv`).
- `P. Habitable` value counts: `{'0': 3820, '1': 55}` (binary 0/1; no missing values).
- Duplicate raw `P. Name` rows: **0**; duplicate normalized `P. Name` rows: **0** (see `duplicate_normalized_names.csv`).
- `P. Habitable == 1` & `P. Habitable Class == 'non-habitable'`: **1** (`K2-3 d`; see `anomaly_pos_nonhabitable_class.csv`).
- `P. Habitable == 0` & `P. Habitable Class != 'non-habitable'`: **1** (`Kepler-150 f`; see `anomaly_neg_habitable_class.csv`).
- Negatives with `P. Zone Class == 'Warm'`: **178**; negatives with `P. HZD` in `[-1, 1]`: **178** (`Warm == HZD in [-1, 1]` diffs across all 3,875 rows: **0**).
- **Diagnostic internal-label audit (PHL-EC columns only — NOT a modelling rule):** `(P. Zone Class == 'Warm') & (P. Radius (EU) <= 2.5)` mismatches vs `P. Habitable`: **0/3875**; `(P. Zone Class == 'Warm') & (P. Composition Class in {'rocky-iron','rocky-water'})` mismatches: **0/3875**.
- Among 55 positives: **`P. Mass (EU) > 10`** = **13** (max 26.81 EU; none of those 13 have `P. Min Mass (EU)`), **`S. Teff (K)` outside `[2600, 7200]` K** = **5** (4 TRAPPIST-1 planets at 2550 K + KIC-5522786 b at 8719 K), **`P. Confirmed == 0`** = **11**.

### `P. Habitable` × `P. Habitable Class`

```
P. Habitable Class  hypopsychroplanet  mesoplanet  non-habitable  psychroplanet  thermoplanet   All
P. Habitable                                                                                       
0                                   0           0           3819              1             0  3820
1                                   3          31              1             17             3    55
All                                 3          31           3820             18             3  3875
```

### `P. Habitable` × `P. Zone Class`

```
P. Zone Class  <NA>  Cold   Hot  Warm   All
P. Habitable                               
0                46   345  3251   178  3820
1                 0     0     0    55    55
All              46   345  3251   233  3875
```

### `P. Habitable` × `P. Mass Class`

```
P. Mass Class  <NA>  Jovian  Mercurian  Neptunian  Subterran  Superterran  Terran   All
P. Habitable                                                                           
0                 6    1273          5        809         72          962     693  3820
1                 0       0          0          0          1           30      24    55
All               6    1273          5        809         73          992     717  3875
```

### `P. Habitable` × `P. Composition Class`

```
P. Composition Class  <NA>   gas  iron  rocky-iron  rocky-water  water-gas   All
P. Habitable                                                                    
0                       41  2074    17        1620           44         24  3820
1                        0     0     0          54            1          0    55
All                     41  2074    17        1674           45         24  3875
```

### `P. Habitable` × `S. HabCat` / `P. Confirmed` / `P. Hab Moon`

```
S. HabCat        0    1   All
P. Habitable                 
0             3565  255  3820
1               53    2    55
All           3618  257  3875

P. Confirmed   0     1   All
P. Habitable                
0             11  3809  3820
1             11    44    55
All           22  3853  3875

P. Hab Moon      0   1   All
P. Habitable                
0             3780  40  3820
1               55   0    55
All           3835  40  3875
```

## 2. Observed Ranges Among the 55 Positives

| Field | Non-null / 55 | Min | Max |
|---|---:|---:|---:|
| `P. Radius (EU)` | 55 | 0.7700 | 2.5000 |
| `P. Mass (EU)` | 55 | 0.4100 | 26.8100 |
| `P. Min Mass (EU)` | 18 | 1.27 | 9.9 |
| `P. SFlux Mean (EU)` | 55 | 0.2450 | 2.6979 |
| `P. HZD` | 55 | -0.9900 | 0.9100 |
| `P. ESI` | 55 | 0.5200 | 0.9000 |
| `S. Teff (K)` | 55 | 2550.0 | 8719.0 |

## 3. Snapshot Date Clues

- Max `P. Disc. Year`: **2018** (70 planets).
- Last 10 discovery years: `{'2009': 85, '2010': 116, '2011': 197, '2012': 157, '2013': 190, '2014': 841, '2015': 153, '2016': 1577, '2017': 147, '2018': 70}`.
- Notable benchmark planet presence:

| Planet | Present in `PHL-EC.csv` |
|---|---|
| `TOI-700 d` | `False` |
| `TOI-700 e` | `False` |
| `Teegarden's Star b` | `False` |
| `Teegarden's Star c` | `False` |
| `K2-18 b` | `True` |
| `TRAPPIST-1 e` | `True` |
| `Kepler-1649 c` | `False` |
| `LP 890-9 c` | `False` |
| `Gliese 1002 b` | `False` |
| `TOI-1452 b` | `False` |
| `L 98-59 b` | `False` |
| `LHS 1140 b` | `True` |
| `Proxima Cen b` | `True` |
| `Wolf 1069 b` | `False` |
| `Ross 128 b` | `True` |

## 4. `st_lum` Scale Verification

| Check | N | Corr (log10) | Corr (linear) | Median |diff| (log10) | Median |diff| (linear) |
|---|---:|---:|---:|---:|---:|
| NASA `st_lum` vs PHL `S. Luminosity (SU)` | 3412 | **0.948898** | 0.376708 | **0.0581** | 1.0439 |
| NASA `st_lum` vs Stefan-Boltzmann `R^2*(T/5772)^4` | 6138 | **0.984936** | 0.219497 | **0.0281** | 1.1031 |

- `st_lum` range in NASA CSV: `[-6.0900, 3.8000]`
- `st_lum` range in `exoplanet_model_dataset.csv`: `[-3.2573, 3.1700]`
- `st_lum` range in `matched_data.csv`: `[-3.2573, 1.2538]`
- `S. Luminosity (SU)` range in `PHL-EC.csv`: `[0.000001, 622.2667]`

- **Conclusion:** `st_lum` in NASA `pscomppars` and both processed modelling CSVs is **confirmed `log10(L / L_sun)`**, whereas `S. Luminosity (SU)` in `PHL-EC.csv` is **linear solar luminosity (`L / L_sun`)**.
