# Research Methodology

## 1. Research Objective

This study investigates whether stellar and planetary-system environmental information can improve the prioritization of potentially habitable exoplanet candidates beyond the information provided by the Transmission Spectroscopy Metric (TSM).

The study compares three machine-learning configurations:

- **Model 1 — TSM-only:** Uses the Transmission Spectroscopy Metric as its sole predictive feature.
- **Model 2 — Environmental-only:** Uses planetary and stellar environmental parameters.
- **Model 3 — Combined:** Uses TSM together with the environmental parameters.

A secondary objective is to investigate whether uncertainty-based active learning can identify PHL-positive planetary systems more efficiently than random sampling under a limited candidate-acquisition budget.

The target variable is the Potentially Habitable Exoplanets Catalog classification (`p_habitable`). It is treated as a catalog-derived proxy label rather than verified evidence of habitability.

## 2. Dataset Collection

Two astronomical datasets were used.

### 2.1 NASA Exoplanet Archive

Planetary and stellar parameters were collected from the NASA Exoplanet Archive, using its Planetary Systems Composite Parameters dataset.

The dataset provides physical and observational characteristics of confirmed exoplanets and their host stars.

Relevant planetary parameters included:

- Planetary radius (`pl_rade`)
- Planetary mass (`pl_bmasse`)
- Planetary density (`pl_dens`)
- Equilibrium temperature (`pl_eqt`)
- Incident stellar flux (`pl_insol`)
- Orbital semi-major axis (`pl_orbsmax`)
- Orbital eccentricity (`pl_orbeccen`)
- Orbital period (`pl_orbper`)

Relevant stellar parameters included:

- Stellar effective temperature (`st_teff`)
- Stellar luminosity (`st_lum`)
- Stellar metallicity (`st_met`)
- Stellar mass (`st_mass`)
- Stellar radius (`st_rad`)
- Stellar age (`st_age`)

The dataset also provided observational information, including host-star J-band magnitude (`sy_jmag`), which was required for calculating TSM.

### 2.2 PHL Exoplanet Catalog

The Potentially Habitable Exoplanets Catalog was used to obtain the classification target.

The original catalog contained 3,875 records:

- 3,820 records classified as non-habitable (`p_habitable = 0`).
- 55 records classified as potentially habitable (`p_habitable = 1`).

The classification distribution was highly imbalanced, with approximately 1.42% positive records.

The `p_habitable` column was selected as the binary target variable.

These labels represent the catalog's classification criteria and should not be interpreted as confirmed habitability or evidence of life.

## 3. Data Cleaning and Dataset Integration

### 3.1 Planet Name Normalization

The NASA and PHL datasets used different naming conventions for some planets.

To facilitate matching, planet names were normalized by:

- Converting names to lowercase.
- Removing spaces.
- Removing hyphens.

The normalized identifiers were used to establish the initial correspondence between records.

Duplicate normalized identifiers were checked before merging.

### 3.2 TSM Dataset Integration

A separate TSM dataset was prepared from the NASA Exoplanet Archive parameters.

To associate the calculated TSM values with the PHL-labelled records, a composite matching procedure was used.

The matching procedure relied on:

- Host-star identifier (`hostname`).
- The twelve planetary and stellar environmental parameters used in the predictive models.

Records with incomplete matching features were excluded from this exact composite matching procedure.

A one-to-one merge was performed to prevent ambiguous record associations.

An exact duplicate record identified during preprocessing was removed.

The final matched dataset contained:

| Category | Records |
|---|---:|
| Total matched records | 2,587 |
| Negative records | 2,558 |
| Positive records | 29 |
| Positive-class proportion | 1.12% |

This matching procedure reduced the number of positive records available for modeling.

Consequently, the final experimental population represents the matched subset rather than the entire original NASA or PHL catalog.

This restriction is an important limitation of the study.

## 4. Transmission Spectroscopy Metric Calculation

### 4.1 Purpose of TSM

The Transmission Spectroscopy Metric estimates the relative suitability of a transiting exoplanet for atmospheric characterization using transmission spectroscopy.

It is an observational prioritization metric, not a measure of planetary habitability.

### 4.2 Calculation

TSM was calculated using the formulation described by Kempton et al. (2018):

TSM = S × (Rp³ × Teq) / (Mp × Rs²) × 10^(-J/5)

Where:

- S = Radius-dependent scale factor.
- Rp = Planetary radius in Earth radii.
- Teq = Planetary equilibrium temperature.
- Mp = Planetary mass in Earth masses.
- Rs = Stellar radius in solar radii.
- J = Host-star J-band magnitude.

### 4.3 Radius-dependent Scale Factors

The scale factor was selected according to planetary radius:

| Planetary radius | Scale factor |
|---|---:|
| Rp ≤ 1.5 Earth radii | 0.19 |
| 1.5 < Rp ≤ 2.75 Earth radii | 1.26 |
| 2.75 < Rp < 4 Earth radii | 1.28 |
| Rp ≥ 4 Earth radii | 1.15 |

The calculated values were compared with the published NASA TSM values to assess implementation consistency.

The calculated TSM was retained as the predictive feature, while the published NASA TSM values were used as a reference for validation.

The validation comparison showed substantial agreement, although some discrepancies remained. These may arise from differences in underlying parameter values, precision, or implementation conventions.

The calculated TSM was subsequently integrated into the matched modeling dataset.

## 5. Feature Selection

The final environmental feature set consisted of twelve parameters.

| Category | Feature | Description |
|---|---|---|
| Planetary | `pl_rade` | Planetary radius |
| Planetary | `pl_bmasse` | Planetary mass |
| Planetary | `pl_dens` | Planetary density |
| Planetary | `pl_eqt` | Equilibrium temperature |
| Planetary | `pl_insol` | Incident stellar flux |
| Orbital | `pl_orbsmax` | Orbital semi-major axis |
| Orbital | `pl_orbeccen` | Orbital eccentricity |
| Stellar | `st_teff` | Stellar effective temperature |
| Stellar | `st_lum` | Stellar luminosity |
| Stellar | `st_met` | Stellar metallicity |
| Stellar | `st_mass` | Stellar mass |
| Stellar | `st_age` | Stellar age |

Orbital period (`pl_orbper`) was excluded because it was highly correlated with orbital semi-major axis (`pl_orbsmax`), with a correlation coefficient of approximately 0.997 in the examined dataset.

Host-star identifier (`hostname`) was retained for group-based splitting and was not used as a predictive feature.

The three model configurations were therefore:

**Model 1 — TSM-only**

One feature: `calculated_tsm`.

**Model 2 — Environmental-only**

Twelve environmental features.

**Model 3 — Combined**

Thirteen features: TSM plus the twelve environmental features.

## 6. Data Preprocessing and Model Architecture

A machine-learning pipeline was constructed using Scikit-learn.

Each model used the following preprocessing and classification stages:

1. Median imputation.
2. Standard scaling.
3. Logistic regression.

The logistic regression classifier used:

- Maximum iterations: 3,000.
- Class weighting: balanced.
- Random state: 42.

Class weighting was introduced to address the severe class imbalance by assigning greater training importance to the minority class.

The complete preprocessing pipeline was fitted using training data rather than the complete dataset to avoid preprocessing leakage.

The matched dataset contained complete values for the selected matching and modeling features after the strict matching procedure. The imputation stage was nevertheless retained in the reusable model pipeline.

## 7. Group-Aware Model Evaluation

Multiple planets can orbit the same host star. Consequently, randomly splitting individual planetary records could allow planets from the same system to appear in both training and testing datasets.

This would risk overly optimistic evaluation.

To reduce this risk, host-star identifiers were used as grouping variables.

### 7.1 Final Development/Test Split

A five-fold StratifiedGroupKFold splitter was configured with:

- Number of folds: 5.
- Shuffling: enabled.
- Random state: 42.

The first fold was used to establish the development and test datasets.

The resulting datasets were:

| Dataset | Records |
|---|---:|
| Development | 2,070 |
| Test | 517 |

The test set contained:

- 512 negative records.
- 5 positive records.

Host-star overlap between the development and test datasets was checked and ruled out.

The test set was kept separate from model training and active-learning acquisition.

### 7.2 Cross-Validation

Five-fold StratifiedGroupKFold cross-validation was also performed on the matched dataset.

Out-of-fold predictions were generated so that each record received a prediction from a model that had not trained on that record.

The following metrics were examined:

- Average Precision.
- Brier Score.
- Precision.
- Recall.
- F1-score.
- Top-K precision and recall.

Average Precision was particularly important because of the extreme class imbalance.

## 8. Probability Estimation and Calibration

The trained logistic regression models produced continuous scores that were converted into positive-class probabilities.

Because class weighting can alter the effective training class distribution, raw model probabilities were not automatically assumed to represent calibrated probabilities.

A nested, group-aware sigmoid calibration experiment was performed.

The procedure used:

1. An outer five-fold StratifiedGroupKFold evaluation.
2. An inner four-fold group-aware cross-validation procedure within each outer training partition.
3. Inner out-of-fold decision scores to train the sigmoid calibrator.
4. Evaluation of calibrated predictions on the corresponding outer test partition.

Raw and calibrated predictions were compared using:

- Brier Score.
- Log Loss.
- Reliability diagrams.
- Predicted probability distributions.

Calibration results were treated as preliminary because of the small number of positive records and the resulting uncertainty in calibration estimates.

The predicted probabilities describe model confidence in the PHL-derived classification label. They are not direct probabilities of actual planetary habitability.

## 9. Active Learning Experiment

A secondary experiment investigated whether uncertainty-based sampling could discover PHL-positive planetary systems more efficiently than random sampling.

The active-learning experiment used the environmental-only model.

This choice allowed the acquisition experiment to investigate whether the environmental model could guide the selection of additional planetary systems for labeling.

### 9.1 Development and Test Separation

The development dataset was used for active-learning simulations.

The untouched test dataset was excluded from:

- Initial labeled-set construction.
- Model fitting during acquisition.
- Candidate selection.
- Oracle label revelation.

The development dataset contained 2,070 records, including 24 positive records.

The test dataset contained 517 records, including 5 positive records.

### 9.2 Initial Labeled and Unlabeled Pools

Within the development dataset, group-aware stratified splitting was used to create an initial labeled pool and an unlabeled pool.

The initial labeled pool contained approximately 20% of the development records.

Only planetary systems belonging to the selected initial labeled pool were available for model training.

The remaining systems formed the acquisition pool.

### 9.3 Acquisition Strategies

Two acquisition strategies were compared.

**Random Sampling**

Planetary systems were selected randomly from the unlabeled pool.

**Uncertainty Sampling**

The environmental-only model generated positive-class probabilities.

Uncertainty was estimated using the distance of predicted probabilities from 0.5:

Uncertainty score = 1 − 2 × |p − 0.5|

Higher values represented predictions closer to the decision boundary.

Planet-level uncertainty scores were aggregated by host-star identifier to obtain a system-level acquisition score.

This ensured that acquisition operated on complete planetary systems rather than treating every planet as an independent acquisition unit.

### 9.4 Acquisition Budget

Each simulation used:

- 10 planetary systems acquired per round.
- 5 acquisition rounds.
- 50 total acquired systems.

After each acquisition round, the newly selected systems' labels were revealed and added to the labeled dataset.

The model was retrained before the next uncertainty-based acquisition round.

### 9.5 Repeated Paired Simulations

The experiment was repeated across 30 valid simulation seeds.

For each seed:

- Random and uncertainty strategies shared the same initial labeled pool.
- Both strategies used the same development dataset.
- Each strategy acquired 50 planetary systems.
- Positive planetary records and positive planetary systems discovered were recorded.

The primary comparison was the number of PHL-positive planetary systems discovered.

A paired comparison was appropriate because both strategies began with the same labeled pool within each simulation.

### 9.6 Statistical Comparison

A Wilcoxon signed-rank test was used to compare paired outcomes.

Bootstrap resampling was also used to estimate a 95% confidence interval for the mean paired difference.

The statistical analysis evaluated consistency across repeated splits and seeds on the same underlying dataset.

It was not interpreted as validation across independent astronomical datasets.

## 10. Final Test Evaluation

After model development and active-learning experiments, the three model configurations were trained on the development dataset and evaluated on the untouched test dataset.

The final evaluation compared:

- TSM-only.
- Environmental-only.
- Combined TSM and environmental features.

The following metrics were calculated.

### 10.1 Average Precision

Average Precision measures ranking performance with emphasis on the positive class and is useful under severe class imbalance.

### 10.2 ROC-AUC

ROC-AUC measures the model's ability to rank positive examples above negative examples across classification thresholds.

### 10.3 Precision, Recall and F1-score

These metrics were calculated using a probability threshold of 0.5 for the final classification comparison.

### 10.4 Brier Score

Brier Score measured the mean squared difference between predicted probabilities and observed binary labels.

An all-negative prediction baseline was also calculated to provide a reference under the highly imbalanced class distribution.

### 10.5 Top-K Candidate Prioritization

The models were also evaluated by ranking test records according to predicted positive-class probability.

Precision@K and Recall@K were calculated for:

- K = 10.
- K = 20.
- K = 50.
- K = 100.

This evaluation examined whether the models could place PHL-positive candidates near the top of a prioritized candidate list.

## 11. Model Persistence

After final evaluation, all three trained model pipelines were saved using Joblib.

The saved models were:

- `tsm_only_model.joblib`
- `environmental_only_model.joblib`
- `combined_model.joblib`

A metadata file was also generated to record model configurations and feature definitions.

Each saved model was subsequently loaded and tested to verify that it could produce positive-class probability predictions.

The saved pipelines preserve preprocessing and classification steps together, allowing consistent inference on new records.

## 12. Methodological Limitations

Several limitations must be considered when interpreting the experimental findings.

1. **Catalog-derived target:** The PHL classification is a proxy label and does not establish actual habitability.

2. **Severe class imbalance:** The matched dataset contains only 29 positive records, limiting the statistical power of the experiments.

3. **Strict record matching:** Composite matching reduced the number of available records and excluded some positive examples. The resulting dataset may not represent the full catalog population.

4. **Small final test set:** Only five positive examples were available in the untouched test set. Final test metrics are therefore highly sensitive to individual observations.

5. **Probability calibration:** Calibration estimates are preliminary and require evaluation on larger, independently labelled datasets.

6. **TSM interpretation:** TSM estimates atmospheric characterization potential, not habitability. Its inclusion should not be interpreted as a direct habitability measurement.

7. **Feature dependence:** Some environmental parameters are physically related to one another, and TSM itself is calculated using several physical and observational parameters. Their contributions are therefore not necessarily independent.

8. **Active-learning simulation:** The repeated simulations reuse the same underlying development dataset. They measure robustness across initial splits and random seeds, not performance across independent astronomical populations.

9. **External validity:** Further evaluation on larger datasets and independently validated atmospheric or habitability-related outcomes is required before making broader claims.

## 13. Reproducibility

The experiments were implemented in Python using Scikit-learn, Pandas, NumPy, SciPy and Matplotlib.

Random seeds were fixed where applicable to support reproducibility.

The experiment generated the following categories of artifacts:

- Processed matched datasets.
- Model evaluation metrics.
- Out-of-fold predictions.
- Calibration results.
- Active-learning simulation results.
- Statistical comparison results.
- Final test predictions.
- Saved model pipelines.
- Research figures.

These artifacts provide the basis for reproducing the reported experimental results and for developing a prediction interface using the saved models.