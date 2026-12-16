# Exploratory Data Analysis (EDA) Results
## Research: Uncertainty-Calibrated Active Learning for Exoplanet Habitability Follow-up Under Extreme Class Imbalance

---

## 1. Research Objective

The purpose of this exploratory data analysis is to understand the structure, distribution, and relationships within the exoplanet dataset before developing machine learning models.

The primary objective is to investigate which planetary and stellar properties are associated with the Planetary Habitability Laboratory (PHL) catalog's potentially habitable classification.

The analysis will also help us:

- Identify useful candidate features.
- Understand class imbalance.
- Investigate missing values.
- Detect correlations and redundant features.
- Identify potential target leakage.
- Prepare a scientifically defensible feature set for machine learning.

**Important scientific distinction:** The `p_habitable` variable represents the PHL catalog's classification. It does not establish that a planet is actually habitable or contains life. Our models initially aim to learn patterns associated with this catalog classification.

---

# 2. Dataset Overview

The dataset contains information about exoplanets, their host stars, orbital properties, and habitability-related classifications.

| Property | Observation |
|---|---:|
| Total observations | 3,875 |
| Total features | 69 |
| Unique host stars | 2,906 |
| Positive observations | 55 |
| Negative observations | 3,820 |
| Positive class percentage | 1.42% |
| Negative class percentage | 98.58% |

The dataset contains planetary measurements, stellar measurements, orbital parameters, and derived habitability-related properties.

The dataset has a significant class imbalance, which is one of the central challenges of this research.

---

# 3. Target Variable Analysis

Target variable: `p_habitable`

Distribution:

| Class | Count | Percentage |
|---|---:|---:|
| 0 — Not classified as potentially habitable | 3,820 | 98.58% |
| 1 — Classified as potentially habitable | 55 | 1.42% |
| Total | 3,875 | 100% |

The negative-to-positive ratio is approximately 69.5:1.

### Observations

1. The dataset is extremely imbalanced.
2. Only 55 observations belong to the positive class.
3. A model predicting every observation as negative would achieve approximately 98.58% accuracy.
4. Therefore, accuracy alone cannot measure model performance effectively.

### Implications for modelling

We should prioritize:

- Precision
- Recall
- F1-score
- Precision-Recall AUC (PR-AUC)
- ROC-AUC as a secondary metric
- Probability calibration

The model must be evaluated on its ability to identify the minority class rather than simply predicting the majority class.

---

# 4. Host-Star System Analysis

The dataset contains 3,875 planets distributed across 2,906 unique host stars.

Important observations:

- 640 host stars have multiple planets in the dataset.
- 47 host-star systems contain at least one potentially habitable planet.
- The 55 positive planets are distributed across these 47 systems.

Distribution of positive planets per host-star system:

| Positive planets per system | Number of systems |
|---|---:|
| 1 | 42 |
| 2 | 3 |
| 3 | 1 |
| 4 | 1 |
| Total | 47 |

Examples of systems with multiple potentially habitable planets:

| Host star | Total planets | Positive planets |
|---|---:|---:|
| TRAPPIST-1 | 7 | 4 |
| GJ 667 C | 6 | 3 |
| GJ 180 | 2 | 2 |
| Kepler-296 | 5 | 2 |
| Kepler-62 | 5 | 2 |

### Important observation

Planets belonging to the same host star are not completely independent observations.

A random row-based train-test split could place planets from the same stellar system in both training and testing datasets.

This could introduce information leakage through shared host-star characteristics.

**Decision:** Use group-aware splitting based on `s_name` when evaluating models. The limited number of positive host-star systems must also be considered when designing validation experiments.

---

# 5. Planetary Mass Analysis

Feature: `p_mass_eu`

Planetary mass is measured in Earth masses.

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Mean mass | 587 | 7.64 |
| Median mass | 12.2 | 6.4 |
| Minimum | 0 | 0.41 |
| Maximum | 29,759 | 26.8 |

Additional observations:

- 33 planetary mass values are missing.
- The overall distribution is extremely right-skewed.
- The negative class contains extremely massive observations, which significantly increase its mean.
- The median is more representative than the mean for comparing the two groups.

### Scientific interpretation

Planetary mass influences gravitational properties.

Surface gravity:

g = GM/R²

Escape velocity:

v = √(2GM/R)

Where:
- G represents the gravitational constant.
- M represents planetary mass.
- R represents planetary radius.

These properties are relevant to atmospheric retention.

However, atmospheric retention also depends on temperature, atmospheric composition, stellar radiation, and other physical processes.

**Observation:** Potentially habitable planets in this catalog have a lower median mass than the negative class.

**Decision:** Retain planetary mass as a candidate feature. Investigate its relationship with planetary radius and the PHL classification criteria before final inclusion.

---

# 6. Planetary Radius Analysis

Feature: `p_radius_eu`

Planetary radius is measured in Earth radii.

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Mean radius | 5.44 | 1.68 |
| Median radius | 2.79 | 1.69 |
| Minimum | 0.10 | 0.77 |
| Maximum | 28.00 | 2.50 |

There are 12 missing radius observations.

### Scientific interpretation

The potentially habitable group has a substantially lower median planetary radius.

This is consistent with the prevalence of relatively small, potentially rocky planets in the PHL classification.

Planetary mass and radius together can provide information about density and internal structure.

For example:

Relative density = Planetary mass / Planetary radius³

This relationship may be useful for future feature engineering, although we must assess whether derived properties overlap with the catalog's classification criteria.

**Observation:** Planetary radius appears to be an informative candidate feature.

**Decision:** Retain planetary radius for initial modelling experiments.

---

# 7. Stellar Temperature Analysis

Feature: `s_teff_k`

Stellar effective temperature is measured in Kelvin.

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Mean temperature | 5,502 K | 4,027 K |
| Median temperature | 5,614 K | 3,748 K |

There are 99 missing temperature observations.

### Observations

1. Potentially habitable planets in the dataset tend to orbit cooler stars.
2. The difference between the median temperatures of the two groups is substantial.
3. Stellar temperature is related to the spectral characteristics of a star.
4. Stellar temperature is correlated with stellar mass and luminosity.

### Scientific interpretation

Cooler, lower-mass stars generally have longer main-sequence lifetimes than more massive stars.

However, stellar activity and radiation environments also matter. Cooler stars should not automatically be considered more suitable for life.

**Decision:** Retain stellar temperature as a candidate feature.

---

# 8. Stellar Luminosity Analysis

Feature: `s_luminosity_su`

Stellar luminosity is measured relative to the Sun.

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Mean luminosity | 4.81 | 0.299 |
| Median luminosity | 0.905 | 0.038 |

There are 28 missing luminosity observations.

### Observations

1. The median luminosity of stars hosting potentially habitable planets is substantially lower.
2. The positive group has a median stellar luminosity approximately 23.8 times lower than the negative group's median.
3. Stellar luminosity is strongly related to stellar mass and temperature.

### Scientific interpretation

The amount of stellar energy received by a planet depends on stellar luminosity and orbital distance.

A simplified relationship is:

F ∝ L/a²

Where:
- F = Incident stellar flux.
- L = Stellar luminosity.
- a = Orbital distance.

Therefore, luminosity should not be interpreted independently of orbital distance.

**Decision:** Retain stellar luminosity as a candidate feature.

---

# 9. Stellar Mass Analysis

Feature: `s_mass_su`

Stellar mass is measured relative to solar mass.

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Missing | 47 | 0 |
| Mean mass | 0.979 | 0.525 |
| Median mass | 0.97 | 0.53 |
| Minimum | 0.02 | 0.08 |
| Maximum | 4.50 | 1.79 |

### Observations

1. Potentially habitable planets tend to orbit lower-mass stars in this dataset.
2. The median stellar mass of the positive group is approximately half that of the negative group.
3. Stellar mass is associated with stellar luminosity and temperature.
4. Stellar mass influences stellar evolution and main-sequence lifetime.

### Scientific interpretation

Lower-mass stars generally have longer stellar lifetimes and lower luminosities.

However, the relationship between stellar mass, temperature, and luminosity depends on stellar evolutionary stage.

**Decision:** Retain stellar mass as a candidate feature, but investigate its redundancy with luminosity and temperature.

---

# 10. Orbital Distance Analysis

Feature: `p_sem_major_axis_au`

Orbital distance is represented by the semi-major axis in astronomical units (AU).

### Statistical observations

| Statistic | Non-habitable (0) | Potentially habitable (1) |
|---|---:|---:|
| Count | 3,820 | 55 |
| Mean distance | 10.9 AU | 0.330 AU |
| Median distance | 0.108 AU | 0.213 AU |
| Minimum | 0.0014 AU | 0.0214 AU |
| Maximum | 6,900 AU | 1.98 AU |

There are 35 missing orbital-distance observations.

### Important observation

The mean orbital distance of the negative group is much higher than its median.

This indicates an extremely right-skewed distribution, likely influenced by a small number of planets with very large orbital distances.

The median provides a more representative comparison.

Potentially habitable planets have a higher median orbital distance than the negative class.

### Scientific interpretation

Orbital distance determines how far a planet is from its host star.

However, distance alone does not determine the amount of energy received.

A planet orbiting a dim star may need to be closer to receive an amount of energy comparable to a planet orbiting a brighter star.

Therefore, orbital distance and stellar luminosity should be investigated together.

**Decision:** Retain orbital distance as a candidate feature.

---

# 11. Correlation Analysis

Spearman correlation was used to investigate relationships between six numerical features.

### Correlation matrix

| Feature | Mass | Radius | Orbital distance | Stellar mass | Temperature | Luminosity |
|---|---:|---:|---:|---:|---:|---:|
| Planetary mass | 1.00 | 0.88 | 0.41 | 0.26 | 0.06 | 0.26 |
| Planetary radius | 0.88 | 1.00 | 0.34 | 0.32 | 0.14 | 0.32 |
| Orbital distance | 0.41 | 0.34 | 1.00 | 0.12 | 0.02 | 0.17 |
| Stellar mass | 0.26 | 0.32 | 0.12 | 1.00 | 0.74 | 0.93 |
| Temperature | 0.06 | 0.14 | 0.02 | 0.74 | 1.00 | 0.74 |
| Luminosity | 0.26 | 0.32 | 0.17 | 0.93 | 0.74 | 1.00 |

### Major findings

**1. Planetary mass and radius: 0.88**

There is a very strong positive correlation between planetary mass and radius.

These features carry overlapping information, but they describe different physical properties.

**2. Stellar mass and luminosity: 0.93**

This is the strongest correlation in the matrix.

Stellar mass and luminosity are strongly related, particularly for main-sequence stars.

**3. Stellar mass and temperature: 0.74**

Stellar mass and temperature also have a strong positive relationship.

**4. Stellar temperature and luminosity: 0.74**

These properties are also strongly related.

### Implications

High correlation does not automatically mean that one feature must be eliminated.

We should compare models with different feature combinations to determine whether each feature contributes useful predictive information.

For example:

- Planetary mass versus planetary mass and radius.
- Stellar mass versus stellar luminosity.
- Stellar mass, luminosity, and temperature together.

This is particularly relevant when comparing Logistic Regression with tree-based models.

---

# 12. Missing Value Analysis

Missing values were examined during EDA.

Important observations include:

| Feature | Missing observations |
|---|---:|
| `p_min_mass_eu` | 2,727 |
| `p_ts_*` | 2,126 |
| `s_age_gyrs` | 1,553 |
| `p_inclination_deg` | 3,151 |
| `s_distance_pc` | 1,187 |
| `s_appar_mag` | 929 |
| `s_fe_h` | 1,738 |
| `s_radius_su` | 112 |
| `s_teff_k` | 99 |
| `s_mass_su` | 47 |
| `s_luminosity_su` | 28 |
| `p_mass_eu` | 33 |
| `p_radius_eu` | 12 |
| `p_sem_major_axis_au` | 35 |

Some features have substantial missingness and were identified as unsuitable for the initial feature set.

### Additional observations

- Character columns may contain blank strings that are not counted as NA.
- `p_max_mass_eu` is entirely missing.
- `p_int_esi` and `p_surf_esi` have constant values of zero.
- `x` contains almost entirely missing values.
- `s_fe_h` contains an extreme minimum value of -77 that requires validation before use.

### Decisions

1. Do not remove all observations containing missing values.
2. Preserve the original dataset.
3. Perform imputation during model preprocessing.
4. Calculate imputation values using training data only.
5. Exclude features with excessive missingness or no useful variation after checking their definitions.

---

# 13. Target Leakage Investigation

Some dataset features may directly encode or closely reflect the PHL habitability classification.

Potential leakage-related features include:

| Feature | Concern |
|---|---|
| `p_habitable_class` | Direct habitability classification |
| `p_zone_class` | Derived habitable-zone classification |
| `p_mass_class` | Planetary classification |
| `p_composition_class` | Derived composition classification |
| `p_hzd` | Habitability-zone distance indicator |
| `p_hzc` | Habitability-zone classification-related metric |
| `p_hza` | Habitability-zone metric |
| `p_hzi` | Habitability-zone metric |
| `p_esi` | Earth Similarity Index |
| `p_int_esi` | Interior Earth Similarity Index |
| `p_surf_esi` | Surface Earth Similarity Index |

### Important distinction

There are two different modelling objectives:

**Objective A: Reconstructing PHL classifications**

The model learns the relationships between the catalog's measurements and its existing classifications.

**Objective B: Independent candidate prioritization**

The model uses scientifically defensible measurements to prioritize candidates without simply reproducing the catalog's derived classifications.

Objective B is more closely aligned with our intended research direction.

We must investigate the PHL classification methodology and identify which features were used to assign `p_habitable` before finalizing the predictor set.

---

# 14. Preliminary Feature Selection

Based on our EDA, the following six features are promising candidates.

| Feature | Description | Preliminary decision |
|---|---|---|
| `p_mass_eu` | Planetary mass | Retain |
| `p_radius_eu` | Planetary radius | Retain |
| `p_sem_major_axis_au` | Orbital distance | Retain |
| `s_mass_su` | Stellar mass | Retain |
| `s_teff_k` | Stellar effective temperature | Retain |
| `s_luminosity_su` | Stellar luminosity | Retain |

These are preliminary candidates, not yet a finalized leakage-free feature set.

The final selection will depend on:

- Scientific justification.
- PHL classification criteria.
- Feature redundancy.
- Missing-value handling.
- Model performance.
- Stability across validation splits.

---

# 15. Class Imbalance and Modelling Challenges

The dataset has only 55 positive observations.

This creates several challenges:

1. The model may learn to predict the majority class.
2. A small number of positive observations can strongly influence evaluation metrics.
3. Probability calibration may be unreliable with so few positive examples.
4. Group-based splitting reduces the number of independent positive systems available for training and testing.
5. Active-learning experiments may acquire very few positive observations under a small initial labeling budget.

### Undersampling

Possible training configurations to investigate:

- Original class distribution.
- 1:10 positive-to-negative ratio.
- 1:5 positive-to-negative ratio.
- 1:3 positive-to-negative ratio.

Undersampling must only be applied to training data, not the untouched test set.

Since undersampling changes class prevalence, it can also distort predicted probabilities. Calibration must be evaluated on representative data.

### Active learning

Potential strategies:

- Random sampling.
- Uncertainty sampling.
- Margin sampling.

All strategies should use equivalent initial labeled sets, acquisition budgets, and repeated experimental seeds.

The test set must remain untouched throughout active-learning experiments.

---

# 16. Final EDA Conclusions

The analysis produced the following observations:

1. The dataset has extreme class imbalance, with only 1.42% positive observations.
2. Potentially habitable planets in the catalog tend to have lower planetary mass.
3. They also tend to have smaller planetary radii.
4. Their host stars tend to have lower stellar masses.
5. Their host stars tend to have lower stellar temperatures.
6. Their host stars tend to have lower luminosities.
7. Their median orbital distances are higher than those of the negative class.
8. Planetary mass and radius are strongly correlated.
9. Stellar mass and luminosity are extremely strongly correlated.
10. Stellar temperature is also strongly correlated with stellar mass and luminosity.
11. Multiple planets belonging to the same host-star system create a potential train-test leakage problem.
12. Several catalog-derived habitability features may introduce target leakage.

These are associations observed in the dataset, not proof of causal relationships or universal rules of planetary habitability.

---

# 17. Next Steps: Transition to Model Development

The main exploratory analysis is complete.

The next phase should focus on:

### Step 1: Verify target construction

Review PHL documentation to establish how `p_habitable` is assigned and which measurements contribute to the classification.

### Step 2: Finalize predictors

Select scientifically defensible features and exclude identifiers and direct classification-derived variables.

### Step 3: Feature engineering

Investigate physically meaningful derived variables, such as:

- Relative surface gravity.
- Relative escape velocity.
- Planetary density.

These should be evaluated for potential overlap with the PHL classification criteria.

### Step 4: Dataset preparation

- Handle missing values.
- Encode categorical variables if required.
- Scale numerical variables where appropriate.
- Build preprocessing pipelines.
- Keep preprocessing fitted only on training data.

### Step 5: Group-aware validation

Use host-star identity (`s_name`) to prevent planets from the same system appearing in both training and testing datasets.

### Step 6: Baseline models

Begin with:

1. Logistic Regression.
2. Random Forest.
3. XGBoost.

### Step 7: Active-learning experiments

Compare random sampling, uncertainty sampling, and margin sampling using equal labeling budgets and repeated experimental runs.

---

## Overall Conclusion

The EDA indicates that planetary properties, stellar properties, and orbital characteristics are associated with the PHL catalog's potentially habitable classification.

The most important modelling challenges are the extreme class imbalance, limited number of positive host-star systems, correlated predictors, and possible target leakage from catalog-derived features.

The next stage is to establish a defensible feature set and develop baseline models before evaluating uncertainty-calibrated active-learning strategies.
