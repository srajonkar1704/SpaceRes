# Conclusion and Future Direction

## 1. Research Overview

This research investigated whether combining the Transmission Spectroscopy Metric (TSM) with stellar and planetary-system environmental information improves the prioritization of potentially habitable exoplanet candidates.

The study also explored whether uncertainty-based active learning could identify PHL-positive planetary systems more efficiently than random sampling under extreme class imbalance.

Two connected experiments were conducted:

1. A comparative machine-learning experiment evaluating TSM-only, Environmental-only, and Combined models.
2. An active-learning experiment comparing uncertainty-based acquisition against random acquisition.

The analysis used data from the NASA Exoplanet Archive and the Planetary Habitability Laboratory (PHL) catalog.

## 2. Main Findings: Model Comparison

Three logistic regression models were developed:

- **TSM-only:** Uses the calculated Transmission Spectroscopy Metric.
- **Environmental-only:** Uses 12 stellar and planetary-system environmental features.
- **Combined:** Uses TSM together with the environmental features.

The final evaluation was conducted on an untouched, host-system-separated test set containing 517 records, including only five PHL-positive records.

The results were:

| Model | Average Precision | ROC-AUC | Brier Score |
|---|---:|---:|---:|
| TSM-only | 0.0137 | 0.5605 | 0.2520 |
| Environmental-only | 0.4100 | 0.9918 | 0.0277 |
| Combined | 0.4027 | 0.9914 | 0.0269 |

The Environmental-only model achieved the highest Average Precision and ROC-AUC on the final test set. The Combined model achieved a marginally lower Brier score, although both environmental models had Brier scores worse than the all-negative baseline.

The TSM-only model performed poorly at identifying PHL-positive examples. It did not identify any positive examples among its top 100 ranked test candidates.

The Environmental-only and Combined models both identified all five positive test examples within their top 20 ranked candidates.

These findings suggest that the environmental features used in this experiment were more informative for reproducing the PHL classification labels than TSM alone.

However, adding TSM to the environmental features did not improve final test-set ranking performance. Although the Combined model achieved a slightly higher Average Precision than the Environmental-only model during cross-validation, this difference did not persist on the final test set.

Therefore, the experiment does not establish that adding TSM provides a consistent incremental improvement over environmental features.

## 3. Main Findings: Active Learning

The second experiment evaluated uncertainty-based active learning against random sampling.

Both strategies operated on planetary systems rather than treating every planet as an independent acquisition. The experiment used 30 paired simulations with the same initial labeled pool for both strategies within each simulation.

Each strategy acquired 50 additional planetary systems over five acquisition rounds.

The average cumulative number of PHL-positive systems discovered was:

| Acquisition Budget | Random Sampling | Uncertainty Sampling |
|---|---:|---:|
| 10 systems | 4.40 | 5.30 |
| 20 systems | 4.50 | 6.20 |
| 30 systems | 4.60 | 6.50 |
| 40 systems | 4.73 | 7.53 |
| 50 systems | 4.77 | 9.07 |

After acquiring 50 systems, uncertainty sampling discovered an average of 9.07 cumulative positive systems, compared with 4.77 for random sampling.

The mean paired difference was 4.30 positive systems, with a bootstrap 95% confidence interval of approximately 3.67–4.97.

Uncertainty sampling outperformed random sampling in all 30 paired simulations. The one-sided Wilcoxon signed-rank test produced a p-value of approximately 7.83 × 10⁻⁷.

These results provide preliminary evidence that uncertainty-based acquisition can improve the discovery of PHL-positive systems within the evaluated dataset and simulation setup.

However, the simulations repeatedly sampled from the same development dataset. They do not represent 30 independent astronomical datasets or demonstrate equivalent performance in real telescope observation campaigns.

## 4. Probability Calibration

Probability calibration was investigated because the research aims to support candidate prioritization rather than produce only binary classifications.

A group-aware sigmoid calibration procedure was evaluated using nested cross-validation.

The calibrated Environmental-only and Combined models achieved lower Brier scores than their corresponding uncalibrated versions in the cross-validation experiment.

However, calibration must be interpreted cautiously because:

- The dataset contained only 29 positive examples.
- The calibrated evaluation was based on a very small number of positive examples in each fold.
- The models used class weighting to address imbalance.
- Calibration results were obtained through an experimental cross-validation procedure and do not establish reliable probabilities for previously unseen astronomical populations.

The resulting probabilities should be interpreted as estimates of agreement with the PHL classification labels under the experimental data distribution, not as probabilities that a planet is genuinely habitable or supports life.

## 5. Answer to the Research Question

The central research question was:

**Does adding stellar and planetary-system environmental information to the Transmission Spectroscopy Metric improve the prioritization of exoplanet candidates?**

The experimental findings indicate that environmental information substantially improves prioritization compared with TSM alone when evaluated against the PHL-derived classification labels.

However, the Combined model did not outperform the Environmental-only model on the final test set. Consequently, this study does not demonstrate that TSM contributes consistent additional predictive value once the selected environmental features are already available.

This distinction is important because TSM measures the potential suitability of a planet for atmospheric transmission spectroscopy. It is not a direct measure of habitability. Similarly, the PHL classification used here is a catalog-derived proxy label rather than independently verified evidence of habitability.

The most defensible conclusion is that **environmental features were more useful than TSM alone for reproducing the selected PHL labels in this experiment, while the incremental value of adding TSM remains unproven.**

## 6. Research Limitations

Several limitations affect the interpretation and generalizability of the findings:

1. **Limited positive examples:** The final matched dataset contained only 29 positive records, and the untouched test set contained only five.

2. **Catalog-derived labels:** The target variable represents PHL catalog classifications rather than experimentally confirmed planetary habitability.

3. **Matching-related selection bias:** Strict matching and complete-feature requirements reduced the dataset from 3,465 initially matched records to 2,587 final records. The number of positive records decreased from 49 to 29.

4. **Feature dependence:** Some environmental features overlap physically or mathematically with quantities used in TSM calculation. The models therefore do not represent completely independent sources of information.

5. **Model limitations:** Logistic regression provides an interpretable baseline but may not capture nonlinear relationships between stellar, planetary, and orbital characteristics.

6. **Small test set:** Performance estimates, particularly ROC-AUC and recall, are unstable when only five positive examples are available.

7. **Calibration uncertainty:** The small number of positive examples limits the strength of conclusions about probability calibration.

8. **Active-learning simulation:** Repeated simulations reused the same development dataset and relied on existing catalog labels as the oracle.

These limitations mean that the results should be considered preliminary rather than a validated astronomical prediction system.

## 7. Future Work

Several improvements could strengthen this research:

### 7.1 Expand and Improve the Dataset

- Incorporate additional confirmed and candidate exoplanets.
- Improve matching between NASA and PHL records.
- Investigate the positive examples excluded during strict matching.
- Evaluate the impact of missing-data handling rather than relying exclusively on complete-case selection.
- Incorporate independently documented atmospheric characterization outcomes where suitable data are available.

### 7.2 Improve Model Development

- Evaluate nonlinear models such as Random Forest, XGBoost, and gradient boosting.
- Perform feature importance and ablation experiments.
- Investigate whether individual environmental features provide complementary information beyond TSM.
- Evaluate additional group-aware validation strategies.
- Examine model stability across different random seeds and dataset splits.

### 7.3 Improve Probability Reliability

- Evaluate alternative calibration methods.
- Use larger validation datasets with more positive examples.
- Examine calibration curves and class-specific probability distributions.
- Assess calibration under changing class prevalence.
- Clearly distinguish catalog-label probabilities from physical habitability estimates.

### 7.4 Extend Active Learning

- Compare additional acquisition strategies, including margin sampling and query-by-committee.
- Investigate different initial labeled-pool sizes and acquisition budgets.
- Evaluate discovery efficiency using independent datasets.
- Explore acquisition strategies that account for the cost and feasibility of astronomical follow-up observations.

### 7.5 Develop a Research Application

The next development phase is to build an application that integrates the trained models and presents candidate prioritization results.

The application should support:

- Exoplanet dataset ingestion.
- TSM calculation and validation.
- Environmental feature processing.
- Candidate scoring using the saved models.
- Ranked candidate lists.
- Uncertainty and probability visualizations.
- Model comparison.
- Active-learning simulation.
- Exportable prediction results.

The application will serve as a research decision-support prototype. It should communicate model limitations and avoid presenting predictions as confirmed habitability assessments.

## 8. Final Conclusion

This research developed an initial machine-learning framework for prioritizing potentially habitable exoplanet candidates using transmission spectroscopy and environmental information.

The experiments demonstrated that environmental features provided substantially stronger ranking performance than TSM alone when reproducing the selected PHL classification labels. However, combining TSM with environmental features did not produce a consistent improvement over the Environmental-only model in the final evaluation.

The active-learning experiment also demonstrated a promising result: uncertainty-based sampling consistently discovered more PHL-positive planetary systems than random sampling across the 30 evaluated simulations.

Together, these findings support further investigation into environmental-feature-based candidate prioritization and uncertainty-guided data acquisition.

Nevertheless, the limited number of positive examples, catalog-derived target labels, strict matching requirements, and small test set prevent strong claims about real-world planetary habitability.

The work should therefore be viewed as a preliminary research prototype and a foundation for larger-scale validation using expanded datasets and independently documented atmospheric characterization outcomes.