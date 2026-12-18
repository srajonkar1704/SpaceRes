# Research Limitations and Future Work

## 1. Introduction

This study investigates the use of stellar and planetary-system environmental information, together with the Transmission Spectroscopy Metric (TSM), for prioritizing potentially habitable exoplanet candidates.

Although the experiments produced promising preliminary results, several methodological and data-related limitations affect the interpretation and generalizability of the findings.

These limitations are discussed below to establish the scope of the conclusions and identify directions for future research.

## 2. Limitations of the Target Classification

The study uses the `p_habitable` classification from the Potentially Habitable Exoplanets Catalog as its target variable.

This classification is a catalog-derived assessment based on available planetary characteristics and selection criteria.

It does not constitute observational confirmation that a planet is habitable.

Consequently:

- The models learn to reproduce patterns associated with PHL classifications.
- A high predicted probability represents stronger model support for the PHL-positive classification.
- It does not represent the probability that a planet contains life.
- It does not establish that a planet has liquid surface water or suitable biological conditions.

Future research should investigate independently validated outcomes, including atmospheric characterization observations and other relevant observational evidence.

## 3. Severe Class Imbalance

The original PHL dataset contained 55 positive records among 3,875 entries.

After matching and preprocessing, the modeling dataset contained only 29 positive records among 2,587 entries, corresponding to approximately 1.12%.

This extreme imbalance creates several challenges:

1. The model has substantially fewer positive examples from which to learn.
2. Evaluation metrics can be sensitive to individual positive observations.
3. Probability estimation and calibration become difficult.
4. The minority class may not be adequately represented across validation and test partitions.

Class-weighted logistic regression was used to reduce the influence of the majority class.

However, class weighting does not create additional positive examples or eliminate the underlying imbalance.

Future work should investigate larger labeled datasets, additional independent sources of positive examples, and imbalance-aware learning approaches.

## 4. Limitations of NASA–PHL Dataset Matching

The original NASA and PHL datasets used different planetary naming conventions.

Name normalization was performed to facilitate initial matching.

Subsequently, a strict composite matching procedure using host-star identifiers and environmental parameters was applied to associate the PHL labels with the TSM records.

The final modeling dataset contained 2,587 records.

The matching procedure reduced the available positive examples from 49 initially matched positive records to 29.

This loss of positive examples may introduce selection bias.

The excluded records may have different physical characteristics or data availability patterns from the retained records.

Therefore, the final results cannot automatically be generalized to all records in either original catalog.

Future work should investigate more comprehensive record-linkage methods, including alternative identifiers and independent verification of ambiguous matches.

## 5. Limitations of TSM

The Transmission Spectroscopy Metric estimates the relative suitability of a transiting exoplanet for atmospheric transmission spectroscopy.

It was not designed to estimate habitability.

Its calculation depends on physical and observational parameters, including planetary radius, planetary mass, equilibrium temperature, stellar radius, and stellar J-band magnitude.

Consequently, TSM and the environmental features are not statistically or physically independent.

The combined model may therefore contain overlapping information.

Furthermore, discrepancies between the independently calculated TSM values and published NASA values indicate that differences in parameter sources, precision, or implementation conventions may affect reproducibility.

Future work should investigate the contribution of individual TSM components and compare alternative atmospheric characterization metrics.

## 6. Feature Dependence and Model Limitations

The environmental model uses twelve planetary and stellar features.

Some of these features are physically related.

For example, orbital period and orbital semi-major axis showed a very high correlation in the examined dataset. Orbital period was therefore excluded.

However, other dependencies remain.

Logistic regression assumes a linear relationship between the input features and the log-odds of the target, unless nonlinear transformations or interaction terms are introduced.

This may limit its ability to represent complex relationships between planetary and stellar characteristics.

Future research should compare the current logistic regression approach with nonlinear models, including Random Forests, gradient boosting, and other suitable classifiers.

Such comparisons should preserve group-aware evaluation and avoid selecting models based solely on the small test set.

## 7. Limitations of Probability Calibration

The study investigated sigmoid calibration using nested group-aware cross-validation.

The calibrated out-of-fold predictions showed improved Brier Scores and Log Loss compared with the raw predictions.

However, calibration remains preliminary for several reasons:

- Only 29 positive examples were available.
- Calibration estimates can be unstable when the positive class is extremely small.
- The inner and outer training procedures may produce differences in decision-score distributions.
- A small number of positive examples limits the reliability of calibration curves.

Additionally, class weighting changes the effective class distribution used during model training.

Consequently, raw logistic regression probabilities should not automatically be interpreted as calibrated probabilities under the original dataset prevalence.

Future work should investigate calibration using larger independent datasets and compare sigmoid calibration with other appropriate methods.

## 8. Limitations of Final Test Evaluation

The final test dataset contained 517 records, including only five positive examples.

Although the test set was separated from the development set using host-star grouping, the small number of positive examples creates substantial uncertainty.

For example, identifying four of five positive records in the top ten produces a promising result, but one additional or missing positive observation would materially change the measured recall.

Similarly, high ROC-AUC values based on five positive observations should not be interpreted as reliable evidence of near-perfect generalization.

The final test results should therefore be described as preliminary evidence from a limited holdout sample.

Future work requires larger group-independent test datasets with substantially more positive examples.

## 9. Limitations of Active Learning

The active-learning experiment compared random sampling with uncertainty sampling using an environmental-only logistic regression model.

Thirty paired simulations were performed on the same underlying development dataset.

Although uncertainty sampling discovered more PHL-positive systems in all 30 simulations, the repeated experiments were not independent astronomical datasets.

The results measure variation across initial labeled pools and random seeds.

They do not establish that uncertainty sampling will produce the same improvement on other catalogs or future observational campaigns.

Additional limitations include:

1. The acquisition strategy used a single uncertainty-based acquisition score.
2. The experiment used an offline simulation with existing labels.
3. The PHL labels were treated as available oracle labels when a system was acquired.
4. The acquisition budget was limited to 50 planetary systems.
5. Other acquisition approaches, including diversity-based and hybrid sampling, were not evaluated.

Future work should investigate alternative acquisition strategies and prospective evaluation using genuinely newly labeled observations.

## 10. Limitations of the Statistical Comparison

The Wilcoxon signed-rank test and bootstrap confidence interval were applied to paired simulation outcomes.

The paired design was useful because random and uncertainty strategies shared the same initial labeled pool within each simulation.

However, all simulations reused the same development dataset.

Therefore, the resulting p-value and confidence interval describe variation across the repeated simulation procedure, not uncertainty across independent astronomical populations.

The statistical result should not be presented as proof of universal superiority.

Future research should repeat the comparison using independent datasets or genuinely independent astronomical samples.

## 11. External Validity

The study uses a matched dataset derived from NASA and PHL catalog records.

Its conclusions are therefore restricted to the available records, selected features, target definition, and experimental procedures.

The results do not establish performance on:

- Every known exoplanet.
- Unconfirmed planetary candidates.
- Future exoplanet discoveries.
- Planets with substantially different observational characteristics.
- Independently confirmed atmospheric or habitability outcomes.

External validation is required before applying the models to broader astronomical populations.

## 12. Future Research Directions

The following extensions could strengthen the study.

### 12.1 Larger and More Diverse Datasets

Increase the number of labeled exoplanets and investigate additional astronomical catalogs.

Improve record matching to reduce the loss of positive examples.

### 12.2 Independent Outcome Validation

Evaluate the models against observational outcomes that are independent of the PHL classification.

Atmospheric detection and characterization outcomes could provide a more relevant basis for studying observational prioritization.

### 12.3 Alternative Machine-Learning Models

Compare logistic regression with nonlinear algorithms.

Investigate whether nonlinear interactions between planetary and stellar features improve ranking performance.

### 12.4 Improved Probability Calibration

Use larger calibration datasets and evaluate calibration on independent observations.

Investigate the effects of class weighting and the original class prevalence on probability interpretation.

### 12.5 Alternative Active-Learning Strategies

Compare uncertainty sampling with:

- Random sampling.
- Diversity-based sampling.
- Hybrid uncertainty-diversity sampling.
- Other group-aware acquisition strategies.

Evaluate performance under different acquisition budgets.

### 12.6 Prospective Evaluation

Use the trained models to prioritize candidates for subsequent investigation.

Compare predicted rankings with newly obtained observational evidence when it becomes available.

### 12.7 Operational Prediction Interface

Develop a software interface that accepts planetary and stellar parameters and returns model scores and candidate rankings.

The interface should clearly communicate the distinction between PHL-label prediction, atmospheric characterization potential, and actual planetary habitability.

## 13. Concluding Remarks

The study provides preliminary evidence that stellar and planetary environmental information can improve the prioritization of PHL-positive exoplanet candidates compared with using TSM alone.

It also demonstrates promising results for uncertainty-based active learning within an offline simulation.

However, the small number of positive records, strict dataset matching, limited holdout evaluation, and lack of independent outcome validation restrict the strength of the conclusions.

These limitations define the next steps required to develop a more reliable and generalizable exoplanet prioritization framework.