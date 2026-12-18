# Experimental Results

## 1. Dataset Preparation Results

The original PHL catalog contained 3,875 records, including 55 records classified as potentially habitable.

After NASA–PHL matching, data cleaning, and strict composite matching with the TSM dataset, the final modeling dataset contained 2,587 records.

| Dataset characteristic | Result |
|---|---:|
| Total matched records | 2,587 |
| Negative records | 2,558 |
| Positive records | 29 |
| Positive-class proportion | 1.12% |
| Unique planetary systems | 1,921 |

The strict matching process reduced the number of available positive examples from 49 initially matched positive records to 29 records in the final modeling dataset.

This reduction is important when interpreting model performance and generalizability.

## 2. TSM Calculation Validation

TSM was calculated using planetary radius, planetary mass, equilibrium temperature, stellar radius, and host-star J-band magnitude.

The calculated values were compared with the published NASA TSM values.

The validation comparison included 4,633 records with calculated TSM values.

The results indicated substantial agreement between the calculated and published values, although some discrepancies remained.

The calculated TSM values were retained as the model input, while NASA's published TSM values served as the validation reference.

TSM was used as an atmospheric characterization prioritization metric, not as a direct indicator of habitability.

## 3. Model Configurations

Three logistic regression models were evaluated.

| Model | Number of features |
|---|---:|
| TSM-only | 1 |
| Environmental-only | 12 |
| Combined | 13 |

All models used median imputation, standard scaling, and class-weighted logistic regression.

Host-star identifiers were used for group-aware splitting and excluded from predictive features.

## 4. Group-Aware Cross-Validation Results

Five-fold StratifiedGroupKFold cross-validation was conducted on the matched dataset.

Out-of-fold predictions were generated for all records.

### 4.1 Ranking and Probability Error

| Model | Average Precision | Brier Score |
|---|---:|---:|
| TSM-only | 0.0132 | 0.2481 |
| Environmental-only | 0.4484 | 0.0234 |
| Combined | 0.4546 | 0.0233 |

The environmental-only and combined models substantially outperformed the TSM-only model in ranking PHL-positive records.

The combined model achieved a small Average Precision improvement over the environmental-only model in cross-validation:

- Environmental-only: 0.4484.
- Combined: 0.4546.
- Absolute difference: 0.0062.

This improvement was small and was not established as statistically significant.

The Brier scores of both environmental models were higher than the all-negative baseline of approximately 0.01121. Therefore, the raw probability estimates should not be considered well calibrated.

### 4.2 Top-K Prioritization

| Model | Precision@10 | Recall@10 | Precision@20 | Recall@20 | Precision@50 | Recall@50 | Precision@100 | Recall@100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TSM-only | 0.00 | 0.000 | 0.00 | 0.000 | 0.00 | 0.000 | 0.00 | 0.000 |
| Environmental-only | 0.20 | 0.069 | 0.45 | 0.310 | 0.50 | 0.862 | 0.29 | 1.000 |
| Combined | 0.20 | 0.069 | 0.50 | 0.345 | 0.50 | 0.862 | 0.29 | 1.000 |

The combined model identified one additional positive record in the top 20 compared with the environmental-only model.

Both environmental models identified all 29 positive records within the top 100 of the pooled out-of-fold ranking.

These results suggest that environmental information was substantially more useful for prioritizing PHL-positive records than TSM alone.

## 5. Probability Calibration Results

A nested group-aware sigmoid calibration experiment was performed.

The calibration procedure used inner out-of-fold decision scores to train sigmoid calibrators and evaluated calibrated predictions on outer test folds.

### 5.1 Brier Score and Log Loss

| Model | Brier Score | Log Loss |
|---|---:|---:|
| All-negative baseline | 0.011210 | 0.387176 |
| TSM-only raw | 0.248073 | 0.682583 |
| TSM-only calibrated | 0.011081 | 0.061284 |
| Environmental-only raw | 0.023363 | 0.098464 |
| Environmental-only calibrated | 0.008942 | 0.029249 |
| Combined raw | 0.023256 | 0.098577 |
| Combined calibrated | 0.008980 | 0.029522 |

Sigmoid calibration substantially improved the Brier Score and Log Loss in the evaluated out-of-fold predictions.

The mean calibrated probabilities were close to the observed positive-class prevalence of approximately 1.12%.

However, the environmental-only and combined models placed all 29 positive examples in their highest probability quintile.

Because the dataset contained very few positive examples, these calibration results should be considered preliminary.

The calibrated predictions do not represent verified probabilities of planetary habitability.

## 6. Active Learning Results

The active-learning experiment compared random sampling with uncertainty sampling.

The environmental-only model was used to estimate uncertainty.

Planetary systems were acquired in batches of ten, over five rounds, giving a total acquisition budget of 50 systems per simulation.

Thirty paired simulations were performed.

### 6.1 Discovery Results

The following table reports mean cumulative positive-system discoveries, including the initial labeled pool.

| Systems acquired | Random | Uncertainty |
|---|---:|---:|
| 10 | 4.40 | 5.30 |
| 20 | 4.50 | 6.20 |
| 30 | 4.60 | 6.50 |
| 40 | 4.73 | 7.53 |
| 50 | 4.77 | 9.07 |

At the final acquisition budget:

| Metric | Random | Uncertainty |
|---|---:|---:|
| Mean cumulative positive systems | 4.77 | 9.07 |
| Standard deviation | 0.94 | 1.70 |
| Mean cumulative positive planet records | 5.30 | 10.20 |
| Mean records acquired | 65.77 | 71.00 |

Uncertainty sampling achieved approximately 90.2% more cumulative positive-system discoveries than random sampling at the 50-system budget.

This is a relative increase in mean cumulative discoveries, not an increase in classification accuracy.

### 6.2 Paired Statistical Comparison

The paired difference was calculated as:

Uncertainty cumulative positive systems minus Random cumulative positive systems.

| Statistic | Result |
|---|---:|
| Paired simulations | 30 |
| Mean paired difference | 4.30 |
| Median paired difference | 4 |
| Standard deviation | 1.878 |
| 95% bootstrap confidence interval | 3.67–4.97 |
| Wilcoxon statistic | 465.0 |
| Wilcoxon p-value | 7.83 × 10⁻⁷ |
| Simulations favoring uncertainty | 30 |
| Simulations favoring random | 0 |

All 30 paired simulations favored uncertainty sampling.

The statistical results indicate a consistent improvement in positive-system discovery within the experimental dataset.

However, the 30 simulations reused the same underlying development dataset. They therefore represent repeated resampling experiments, not 30 independent astronomical datasets.

The results should be interpreted as evidence of robustness across the tested initial splits and random seeds.

## 7. Final Untouched Test-Set Evaluation

The final test evaluation used the fixed group-aware development/test split.

| Dataset | Records | Positive records |
|---|---:|---:|
| Development | 2,070 | 24 |
| Test | 517 | 5 |

The three model configurations were trained using development data and evaluated on the untouched test set.

### 7.1 Final Model Comparison

| Metric | TSM-only | Environmental-only | Combined |
|---|---:|---:|---:|
| Average Precision | 0.0137 | **0.4100** | 0.4027 |
| ROC-AUC | 0.5605 | **0.9918** | 0.9914 |
| Brier Score | 0.2520 | 0.0277 | 0.0269 |
| Precision | 0.0099 | **0.2000** | 0.1852 |
| Recall | 0.8000 | 1.0000 | 1.0000 |
| F1-score | 0.0196 | **0.3333** | 0.3125 |

The environmental-only model achieved the highest Average Precision, ROC-AUC, precision, and F1-score.

The combined model achieved a marginally lower Brier Score, but all three models performed worse than the all-negative Brier baseline.

The environmental-only model therefore showed the strongest ranking performance in this particular test split.

The small difference between the environmental-only and combined models should not be interpreted as statistically significant.

### 7.2 All-Negative Baseline

The test-set all-negative Brier baseline was:

0.009671

All three models produced higher Brier scores.

This indicates that their raw probability estimates were not sufficiently accurate under the observed test-set class distribution.

### 7.3 Top-K Test-Set Results

| Model | Top 10 positives | Top 20 positives | Top 50 positives | Top 100 positives |
|---|---:|---:|---:|---:|
| TSM-only | 0 | 0 | 0 | 0 |
| Environmental-only | 4 | 5 | 5 | 5 |
| Combined | 3 | 5 | 5 | 5 |

The environmental-only model identified four of the five positive test records within its top ten candidates.

Both environmental models identified all five positive records within their top twenty candidates.

The TSM-only model did not identify any positive records within its top 100 candidates.

Because the test set contained only five positive examples, these results should be treated as preliminary.

## 8. Saved Model Artifacts

All three trained model pipelines were saved using Joblib.

| Model artifact | Status |
|---|---|
| `tsm_only_model.joblib` | Saved and verified |
| `environmental_only_model.joblib` | Saved and verified |
| `combined_model.joblib` | Saved and verified |
| `model_metadata.json` | Saved |

Each model was successfully reloaded and tested with sample inputs.

The saved pipelines produced positive-class probability predictions, confirming that the artifacts are usable for subsequent inference development.

## 9. Overall Experimental Findings

The experiments produced four principal observations.

### Finding 1: TSM alone was insufficient for PHL-label prioritization

The TSM-only model demonstrated weak ranking performance in cross-validation and final test evaluation.

This suggests that atmospheric characterization potential, as represented by TSM, does not adequately capture the information needed to reproduce the PHL catalog's classification labels.

### Finding 2: Environmental information substantially improved prioritization

The environmental-only model substantially outperformed TSM-only in both cross-validation and final test evaluation.

Planetary and stellar environmental parameters provided stronger predictive information about the PHL-derived classification target in the matched dataset.

### Finding 3: Adding TSM did not improve final test ranking performance

Although the combined model achieved a marginally higher Average Precision in cross-validation, the environmental-only model performed slightly better on the untouched test set.

The available evidence does not establish that TSM adds predictive value beyond the environmental features.

### Finding 4: Uncertainty sampling improved positive-system discovery

Across all 30 paired simulations, uncertainty sampling discovered more PHL-positive planetary systems than random sampling.

The mean paired improvement was 4.30 cumulative positive systems at the 50-system acquisition budget.

This supports further investigation of uncertainty-based acquisition for prioritizing catalog-labeled exoplanet candidates.

## 10. Summary

The study demonstrates the potential value of stellar and planetary environmental information for prioritizing exoplanet candidates according to PHL catalog classifications.

It also provides preliminary evidence that uncertainty-based active learning can improve the discovery of catalog-positive planetary systems under a constrained acquisition budget.

However, the small number of positive records, strict matching procedure, limited final test positives, and absence of independent outcome validation restrict the strength of the conclusions.

Further work should investigate larger datasets, independent astronomical validation, improved probability calibration, and alternative acquisition strategies.