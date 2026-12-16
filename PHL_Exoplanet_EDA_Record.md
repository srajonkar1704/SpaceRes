# PHL Exoplanet Catalogue Analysis --- EDA Record

**Status:** Completed preliminary exploratory analysis\
**Purpose:** Preserve the work completed while investigating the PHL
habitability catalogue, independently of the newer
candidate-prioritisation research direction.\
**Important distinction:** This document records descriptive findings
about the dataset and its catalogue labels. It does **not** establish
whether any planet is actually habitable or supports life.

------------------------------------------------------------------------

## 1. Why this analysis was performed

The initial analysis explored the PHL exoplanet dataset to understand:

-   the number and distribution of planets and host-star systems;
-   the severe imbalance in the `p_habitable` label;
-   how the positive records differ descriptively from the negative
    records;
-   how PHL's physical and categorical fields relate to the label;
-   missing values, extreme values, and correlations;
-   potential leakage risks if the catalogue label were used as a
    machine-learning target.

This work helped identify limitations in treating `p_habitable` as a
ground-truth habitability label. It also provided practical experience
with R, data manipulation, grouping, filtering, and exploratory
analysis.

## 2. Dataset overview

The working dataset contained:

  -----------------------------------------------------------------------
  Quantity                                                 Observed value
  ------------------------------ ----------------------------------------
  Rows / planet records                                             3,875

  Columns                                                              69

  Unique host-star systems                                          2,906

  Host-star systems with                                              640
  multiple planets               

  Host-star systems containing                                         47
  at least one positive-labelled 
  planet                         

  Positive `p_habitable` records                                       55

  Negative `p_habitable` records                                    3,820

  Positive-label proportion                                        1.419%

  Negative-to-positive ratio                         Approximately 69.5:1
  -----------------------------------------------------------------------

The target was highly imbalanced. A model that predicts every record as
negative could achieve high accuracy while failing to identify the
minority class. Accuracy alone would therefore be an inadequate
evaluation metric.

### Host-star grouping

The 3,875 planet records came from 2,906 host-star systems. Since
multiple planets can orbit the same star, planet records are not
necessarily independent.

If a future supervised experiment uses a train/test split, planets from
the same host-star system should not be allowed to appear in both sets.
A grouped split based on `s_name` is preferable to a random row-level
split because it reduces host-system information leakage.

## 3. Positive-label distribution

There were 55 positive-labelled planets distributed across 47 host-star
systems.

The number of positive planets per positive host-star system was:

    Positive planets in a system   Number of host-star systems
  ------------------------------ -----------------------------
                               1                            42
                               2                             3
                               3                             1
                               4                             1

This shows that most systems with a positive-labelled planet had only
one such planet in the dataset.

## 4. Descriptive characteristics of positive records

The following observations describe the 55 records where
`p_habitable == 1`. They are descriptive properties of this catalogue
subset, not proof of a physical habitability boundary.

### 4.1 Zone classification

-   All 55 positive-labelled planets had `p_zone_class == "Warm"`.

This is a strong association within this particular dataset. It should
not be interpreted as an independently established rule for
habitability.

### 4.2 Habitable-zone distance (`p_hzd`)

For positive-labelled records:

  Statistic          `p_hzd`
  ---------------- ---------
  Minimum              -0.99
  Median               -0.61
  Maximum               0.91
  Missing values           0

The positive records' `p_hzd` values fell within the observed range
above. The variable appears closely related to the catalogue's zone
classification and should be treated as a catalogue-derived or
target-proxy feature in any attempt to independently assess the label.

### 4.3 Planet radius

-   All positive-labelled planets had radius at or below 2.5 Earth
    radii.
-   Median radius was approximately 1.69 Earth radii.

This is a descriptive pattern in the positive subset, not a universal
habitability cutoff.

### 4.4 Planet mass

-   Median mass was approximately 6.4 Earth masses.
-   Observed mass range was approximately 0.41 to 26.8 Earth masses.

### 4.5 Mass-class distribution

Among positive-labelled records:

  `p_mass_class`     Count
  ---------------- -------
  Superterran           30
  Terran                24
  Subterran              1

No positive-labelled records in this working dataset were classified as
Jovian or Neptunian.

### 4.6 Habitability-class distribution

Among positive-labelled records:

  `p_habitable_class`     Count
  --------------------- -------
  Mesoplanet                 31
  Psychroplanet              17
  Hypopsychroplanet           3
  Thermoplanet                3
  Non-habitable               1

The presence of a positive `p_habitable` label alongside a
`p_habitable_class` value of `non-habitable` indicates that the two
fields should not be assumed to be interchangeable. Their definitions
and catalogue semantics need to be checked before either is used in
modelling.

Among negative-labelled records, the observed `p_habitable_class` counts
were 3,819 `non-habitable` and 1 `psychroplanet`.

## 5. Negative records and a simple rule-based check

A simplified rule was tested using:

-   `p_zone_class == "Warm"`, and
-   either a radius between 0.5 and 2.5 Earth radii or a mass between
    0.1 and 10 Earth masses.

This simple filter retained all 55 positive-labelled records, but it
also retained 20 negative-labelled records.

The 20 negative records that passed this simplified check had:

-   radii greater than 2.5 Earth radii;
-   masses between approximately 2.97 and 9.66 Earth masses;
-   19 records classified as Neptunian and 1 as Superterran;
-   `p_hzd` values between approximately -0.92 and 0.49.

This demonstrated that a small collection of broad physical thresholds
was not sufficient to reproduce the catalogue's `p_habitable` labels. It
did **not** establish the exact PHL classification algorithm. The
precise label-generation rules and catalogue version would need to be
verified from the relevant PHL documentation.

## 6. Missing data observations

Several mass and radius fields had substantial missingness:

  Field               Missing records
  ----------------- -----------------
  `p_min_mass_eu`               2,727
  `p_max_mass_eu`               3,875
  `p_mass_eu`                      33
  `p_radius_eu`                    12

In particular, `p_max_mass_eu` was missing for every row in this working
dataset.

These missing values matter when selecting features or building a model.
Rows should not automatically be deleted just because one field is
missing. A later modelling pipeline should inspect missingness and,
where appropriate, fit imputers using training data only.

The meaning and units of each mass field should also be checked before
combining or comparing them. A minimum mass estimate is not necessarily
equivalent to a directly measured mass.

## 7. Extreme `p_hzd` values

Some negative-labelled records had extremely large `p_hzd` values. The
highest examples inspected included:

  Planet                    `p_hzd`   `p_hzc`   `p_hza` `p_zone_class`
  --------------------- ----------- --------- --------- ----------------
  11 Oph b                82,422.85     15.68    464.12 Cold
  FU Tau b                75,700.98     13.37    374.93 Cold
  UScoCTIO 108 b          53,480.59     12.98    332.55 Cold
  2MASS J1450-7841 Ab     40,152.30     22.78    550.24 Cold
  2MASS J1450-7841 Bb     40,152.30     22.78    550.24 Cold
  VHS 1256-1257 b         26,652.06     11.83    247.55 Cold
  GU Psc b                21,756.55     16.24    197.68 Cold
  2M J2126-81 b           17,908.75     12.70    238.96 Cold
  WD 0806-661 B b         12,673.39     10.44    158.99 Cold
  WISE 1217+16 A b        11,972.14     15.96    294.31 Cold

The inspected extreme examples were classified as `Cold`. Their large
values should not automatically be treated as typographical errors or
removed as outliers. They may reflect the physical meaning and scale of
the derived parameter for wide-orbit or substellar companions.

Before using `p_hzd` in any model, its definition, calculation, valid
range, and behaviour for different object types should be understood.

## 8. Correlation observations

The following relatively strong pairwise correlations were observed in
the working dataset:

  Variables                                                Approximate correlation
  ------------------------------------------------------ -------------------------
  Planet mass and planet radius                                               0.88
  Stellar mass and stellar luminosity                                         0.93
  Stellar mass and stellar effective temperature                              0.74
  Stellar effective temperature and stellar luminosity                        0.74
  Planet mass and semi-major axis                                             0.41
  Planet radius and semi-major axis                                           0.34
  Semi-major axis and stellar luminosity                                      0.17

These relationships indicate that some variables carry overlapping
information. Correlation does not by itself establish causation, and a
high correlation does not automatically mean one variable must be
removed. It does, however, motivate careful feature selection and
multicollinearity checks in later modelling.

## 9. Important feature and leakage considerations

The following fields are likely to be derived from, closely related to,
or semantically connected with the PHL classification process:

-   `p_habitable_class`
-   `p_zone_class`
-   `p_mass_class`
-   `p_composition_class`
-   `p_hzd`
-   `p_hzc`
-   `p_hza`
-   `p_hzi`
-   `p_esi`
-   `p_int_esi`
-   `p_surf_esi`
-   `p_s_flux_*`
-   `s_hab_zone_*`

If the task is to predict or reproduce `p_habitable`, including these
fields could allow a model to reconstruct the catalogue's own derived
classification rather than learn from independent raw physical
measurements. This is a potential target-leakage or target-proxy
problem.

Identifiers such as `p_name` and `s_name` should generally not be
treated as ordinary predictive numeric/categorical features. `s_name`
remains useful for grouping records during data splitting.

For the newer independent candidate-prioritisation direction, PHL's
derived labels and scores should not be used as the ground-truth
outcome. The PHL fields can instead be retained for descriptive
comparison or an explicitly labelled external benchmark, with their
limitations stated.

## 10. What this analysis established

The completed EDA supports the following conclusions:

1.  **The label is extremely imbalanced.** Only 55 of 3,875 records were
    positive (1.419%).
2.  **Host systems matter.** The data contain multiple planets per host
    star, so row-wise random splitting could produce leakage.
3.  **Positive records show clear catalogue-level patterns.** All
    positive records were labelled `Warm`, and they tended to have
    relatively small radii and Terran/Superterran mass classes.
4.  **Simple physical thresholds do not reproduce the label.** A broad
    rule retained all positives but also selected 20 negatives.
5.  **Some fields are derived or closely tied to the label.** Using them
    as predictors risks learning the catalogue's own classification
    logic.
6.  **Missingness is substantial in some mass fields.** Feature
    selection and missing-data handling need care.
7.  **Extreme values need scientific interpretation.** The largest
    inspected `p_hzd` values occurred in records classified as `Cold`;
    they should not be removed blindly.
8.  **Several predictors are correlated.** This should be considered in
    later modelling and interpretation.

## 11. What this analysis did not establish

This EDA did not:

-   verify whether any planet is actually habitable;
-   detect life or establish the presence of life;
-   validate the scientific correctness of PHL's classifications;
-   recover the exact PHL labelling algorithm;
-   prove that any one variable causes a planet to be classified as
    habitable;
-   establish that a model trained on `p_habitable` would generalise to
    independent habitability assessment.

The `p_habitable` field must be described as a catalogue label, not a
verified observation of habitability.

## 12. How this work fits the revised research direction

The research direction has since shifted toward **independent candidate
prioritisation** rather than simply predicting PHL's `p_habitable`
labels.

The PHL EDA remains useful and should be preserved as a completed
preliminary dataset audit. It provides:

-   a record of the label imbalance and the limitations of the original
    target;
-   evidence of why catalogue-derived variables should be handled
    cautiously;
-   a warning about host-star grouping and data leakage;
-   a practical foundation for understanding planet and stellar
    properties;
-   a comparison dataset that may be used later, provided it is not
    mistaken for independent ground truth.

The next research dataset can be built from independently sourced
planetary and stellar measurements, including their reported
uncertainties. Observational follow-up information can then be added as
a separate dimension. The research design must still define an
independent evaluation signal or assessment process before claiming that
an active-learning method successfully prioritises genuinely promising
candidates.

## 13. Reproducibility notes and remaining checks

Before treating this as a final scientific result, preserve or record:

-   the exact PHL dataset name, source URL, download date, and version;
-   the exact R script or notebook used for each calculation;
-   the exact definitions and units of the PHL fields;
-   the missing-value conventions used by the source;
-   whether any rows were filtered or transformed before the reported
    counts;
-   the exact rule used for the simplified threshold test.

The numerical findings in this report reflect the working dataset and
analysis outputs recorded during the project. They should be rechecked
from the original data and scripts before publication or formal
submission.

------------------------------------------------------------------------

**Bottom line:** The PHL analysis was not wasted. It exposed target
imbalance, catalogue-derived feature risks, missing-data issues,
host-system leakage risks, and the limitations of treating a catalogue
label as verified habitability. It is a useful, completed exploratory
audit that informs the revised research design.
