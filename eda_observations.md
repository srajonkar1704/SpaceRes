# Exploratory Data Analysis (EDA) – Research Observation Log

**Research Topic:** Uncertainty-Calibrated Active Learning for Exoplanet Habitability Follow-up Under Extreme Class Imbalance

**Dataset:** PHL Habitable Worlds Catalog (HWC)

**Analysis Environment:** R / RStudio

---

## 1. Dataset Overview

The dataset contains information about exoplanets and their host stars.

| Property | Observation |
|---|---:|
| Total observations | 3,875 |
| Total columns | 69 |
| Character columns | 14 |
| Numeric columns | 54 |
| Logical columns | 1 |
| Unique host stars | 2,906 |

The dataset contains planetary properties, stellar properties, orbital characteristics, habitability-related indices, and discovery information.

### Initial observation

The dataset contains a mixture of:
- Planetary physical properties.
- Host-star characteristics.
- Orbital parameters.
- Habitability classifications.
- Discovery-related information.

Not every column will necessarily be useful for predictive modelling. Some columns may introduce target leakage, while others have substantial missing values.

---

## 2. Target Variable Analysis

Our proposed target variable is:

`p_habitable`

We investigated its distribution using:

```r
table(data$p_habitable, useNA = "ifany")
```

### Observed distribution

| Target | Count | Percentage |
|---|---:|---:|
| 0 – Not classified as potentially habitable | 3,820 | 98.58% |
| 1 – Classified as potentially habitable | 55 | 1.42% |
| **Total** | **3,875** | **100%** |

### Observation 1: Extreme class imbalance

Only 55 out of 3,875 planets belong to the positive class.

The ratio of negative to positive observations is approximately:

**69.5 : 1**

This is an extremely imbalanced classification problem.

A model predicting every observation as class 0 would achieve approximately 98.58% accuracy without identifying a single positive candidate.

Therefore, accuracy alone cannot be used to evaluate our model.

### Metrics to consider

- Recall
- Precision
- F1-score
- Precision-Recall AUC (PR-AUC)
- ROC-AUC as a secondary metric
- Calibration metrics and reliability diagrams

---

## 3. Analysis of `p_habitable_class`

We compared the target with the categorical variable `p_habitable_class`.

```r
table(
  data$p_habitable,
  data$p_habitable_class,
  useNA = "ifany"
)
```

### Observed results

| `p_habitable` | hypopsychroplanet | mesoplanet | non-habitable | psychroplanet | thermoplanet |
|---|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 3,819 | 1 | 0 |
| 1 | 3 | 31 | 1 | 17 | 3 |

### Important observations

1. Almost all negative observations are classified as `non-habitable`.
2. Most positive observations are classified as `mesoplanet` or `psychroplanet`.
3. One positive observation is classified as `non-habitable`.
4. One negative observation is classified as `psychroplanet`.

This suggests a strong relationship between `p_habitable` and `p_habitable_class`.

### Potential target leakage

We should not automatically use `p_habitable_class` as a predictive feature.

It may effectively provide the model with information about the target.

We also need to investigate the following features:

- `p_zone_class`
- `p_mass_class`
- `p_composition_class`
- `p_hzd`
- `p_hzc`
- `p_hza`
- `p_hzi`
- `p_esi`

These variables may be directly related to the criteria used to generate the catalog's habitability classifications.

**Research decision pending:** We need to define whether our goal is to reproduce existing PHL classifications or prioritize potentially interesting candidates using independent planetary and stellar properties.

The second objective is currently more interesting for our research.

---

## 4. Inspection of Positive Observations

We extracted all 55 positive planets.

Some examples include:

- GJ 163 c
- GJ 180 b
- GJ 180 c
- GJ 273 b
- Kepler-22 b
- Kepler-186 f
- Kepler-442 b
- K2-18 b
- TRAPPIST-1 e
- TRAPPIST-1 f
- Proxima Cen b
- Ross 128 b
- Wolf 1061 c

### Observations

- All 55 positive observations have `p_habitable = 1`.
- All 55 have `p_zone_class = Warm`.
- Most have `p_composition_class = rocky-iron`.
- Most have either `Terran` or `Superterran` mass classifications.

### Important inconsistency

K2-3 d has:

- `p_habitable = 1`
- `p_habitable_class = non-habitable`

This needs further investigation before finalizing our target definition.

We should also verify the catalog version and documentation associated with this dataset.

**Scientific clarification:** These are planets identified by the catalog as potentially habitable candidates. They should not be described as confirmed habitable planets or planets known to support life.

---

## 5. Missing-Value Analysis

Several features contain missing observations.

Important examples:

| Feature | Missing values | Approximate missing percentage |
|---|---:|---:|
| `p_name_koi` | 2,942 | 76.0% |
| `p_min_mass_eu` | 2,727 | 70.4% |
| `p_ts_min_k` | 2,126 | 54.9% |
| `p_ts_mean_k` | 2,126 | 54.9% |
| `p_ts_max_k` | 2,126 | 54.9% |
| `s_fe_h` | 1,738 | 44.9% |
| `s_age_gyrs` | 1,553 | 40.1% |
| `s_distance_pc` | 1,187 | 30.6% |
| `s_appar_mag` | 929 | 24.0% |
| `p_inclination_deg` | 3,151 | 81.3% |

### Observations

1. Some planetary properties are available for almost all planets.
2. Some stellar properties have substantial missingness.
3. Certain orbital parameters, such as inclination, are missing for most observations.
4. Dropping every row containing a missing value would potentially eliminate a large portion of the dataset.

### Initial approach

We should not perform indiscriminate row deletion.

Instead, we need to:
- Investigate missingness patterns.
- Identify useful features with acceptable completeness.
- Evaluate suitable imputation methods.
- Consider whether missingness itself carries useful information.
- Compare model performance under different feature sets.

---

## 6. Constant and Nearly Empty Features

We calculated the number of distinct non-missing values for numeric columns.

Important findings:

| Feature | Distinct values | Observation |
|---|---:|---|
| `p_int_esi` | 1 | Constant |
| `p_surf_esi` | 1 | Constant |
| `p_max_mass_eu` | 0 | Entirely missing |
| `x` | 1 | Almost entirely missing |

### Initial decision

These features are candidates for removal from the predictive feature set.

However, we should first verify whether any of them have a documented meaning relevant to the research.

Other observations:

- `s_no_planets` has 8 distinct values.
- `s_no_planets_hz` has 5 distinct values.
- `p_eccentricity` has 89 distinct values.

These are not constant features and should not be removed merely because they have relatively few distinct values.

---

## 7. Planetary Mass Distribution

We plotted the distribution of `p_mass_eu` using histograms.

The raw distribution is highly skewed.

We also attempted a logarithmic transformation:

```r
ggplot(data, aes(x = log10(p_mass_eu))) +
  geom_histogram(bins = 50) +
  theme_minimal()
```

### Observations

- There are 33 missing values in `p_mass_eu`.
- The logarithmic transformation also excludes non-positive values.
- Planetary mass has a wide range of values.
- A logarithmic transformation may help represent the distribution more effectively.

### Important caution

We should not remove extreme observations simply because they appear unusual.

We need to investigate whether extreme values represent:
- Genuine planetary properties.
- Measurement uncertainty.
- Catalog errors.
- Unreliable derived estimates.

The mass distribution should also be compared between positive and negative classes.

---

## 8. Host-Star Analysis

We grouped observations by `s_name` to investigate how many planets belong to the same stellar system.

### Results

| Measurement | Result |
|---|---:|
| Total planets | 3,875 |
| Unique host stars | 2,906 |
| Multiple-planet systems | 640 |
| Stars with at least one positive planet | 47 |
| Positive planets | 55 |

### Important observation

Multiple planets can orbit the same star.

This creates a potential data leakage problem during model evaluation.

For example, if two planets from the same stellar system are placed in different partitions, the model may learn host-star characteristics from the training set that also appear in the test set.

### Proposed solution

Use a grouped train/test split based on `s_name`.

All planets belonging to the same host star should be assigned to the same partition.

This will help us evaluate whether the model generalizes to previously unseen stellar systems.

We must also ensure that the grouped split leaves enough positive examples in both training and test sets.

---

## 9. Class Imbalance: Proposed Undersampling Strategy

The dataset has 3,820 negative observations and 55 positive observations.

We discussed reducing the number of negative observations through random undersampling.

Potential experimental configurations:

| Experiment | Positive observations | Negative observations | Ratio |
|---|---:|---:|---:|
| Original | 55 | 3,820 | 1:69.5 |
| A | 55 | 550 | 1:10 |
| B | 55 | 275 | 1:5 |
| C | 55 | 165 | 1:3 |

### Potential advantages

- Reduces class imbalance in the training data.
- Can reduce the influence of the majority class.
- May improve the model's ability to identify rare positive examples.

### Potential disadvantages

- Removes information about the negative population.
- Can increase variance.
- Can produce a training distribution that does not represent the real population.
- Can distort predicted probabilities and affect calibration.

### Proposed comparison

We should eventually compare:

1. Original imbalanced training data.
2. Random undersampling at 1:10.
3. Random undersampling at 1:5.
4. Active-learning-based selection.

We should repeat random undersampling with multiple random seeds.

The untouched test set must retain the original class distribution.

**Important:** Undersampling for conventional model training and constructing an initial labeled set for active learning are different experimental designs. We must not treat them as interchangeable.

---

## 10. Major Research Challenges Identified

At this stage, we have identified five important challenges.

### Challenge 1: Extreme class imbalance

Only 55 positive observations are available.

### Challenge 2: Limited number of positive systems

The positive planets belong to only 47 host-star systems.

A grouped split will make the effective positive sample size particularly important.

### Challenge 3: Potential target leakage

Several catalog fields may encode the criteria used to define the target.

### Challenge 4: Missing data

Several potentially useful planetary and stellar properties have substantial missingness.

### Challenge 5: Uncertainty calibration

Our research specifically investigates uncertainty-calibrated active learning.

Undersampling changes the class distribution and can distort predicted probabilities. We must account for this when evaluating calibration.

---

## 11. Current Research Decisions

| Component | Current status |
|---|---|
| Dataset selection | PHL Habitable Worlds Catalog |
| Target variable | `p_habitable` (provisional) |
| Positive observations | 55 |
| Negative observations | 3,820 |
| Class imbalance | Approximately 69.5:1 |
| Host-star grouping | Required for investigation and evaluation |
| Feature selection | Not finalized |
| Missing-value treatment | Not finalized |
| Target leakage investigation | In progress |
| Undersampling | Proposed |
| Initial labeling budget | Not finalized |
| Active learning strategy | Not implemented |
| Calibration method | Not finalized |
| Model selection | Not started |

---

## 12. Next Steps

Before implementing machine-learning models, the following investigations are required:

1. Compare `p_zone_class` against `p_habitable`.
2. Compare `p_mass_class` against `p_habitable`.
3. Compare `p_composition_class` against `p_habitable`.
4. Investigate the inconsistent classification of K2-3 d.
5. Examine the planetary mass distribution and extreme values.
6. Compare planetary mass distributions across target classes.
7. Investigate the distribution of positive planets across host-star systems.
8. Verify the PHL catalog version and the meaning of its target fields.
9. Finalize the target definition and remove potentially leaking features.
10. Evaluate whether the available positive examples are sufficient for grouped active-learning experiments.

---

## 13. Preliminary Conclusion

The PHL Habitable Worlds Catalog provides a useful starting point for investigating rare-candidate identification.

However, its extreme class imbalance, limited number of positive host-star systems, missing values, and potentially target-derived features create significant methodological challenges.

The next stage should focus on establishing a scientifically defensible prediction task and experimental design.

We should not prioritize achieving high classification accuracy. The central research objective is to determine whether uncertainty-aware active learning can identify potentially interesting candidates more efficiently than random selection under a limited labeling budget.

**Current status: EDA in progress. Model training has not started.**
