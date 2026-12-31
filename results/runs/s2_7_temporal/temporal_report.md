# S2-7 Temporal Evaluation Report (HWC 2026-12-31 Snapshot)

- **Generated (UTC):** 2026-12-31T13:48:10.155258+00:00
- **Snapshot URL:** `https://www.hpcf.upr.edu/~abel/phl/hwc/data/hwc.csv`
- **Snapshot SHA-256:** `cc8a68b0181e87ab00ddae9d7cedb6ead10a43cbaa43fb5fdb349af8aaf20e3a` (`5599` rows, `70` positives: 29 conservative + 41 optimistic)
- **Cohort 1 — Newly added post-2018:** **2126** planets (**28** positives)
- **Cohort 2 — Previously in 2018 PHL-EC (reported separately):** **3473** planets (**42** positives; **12** label changes: `2` gained `0→1`, `10` lost `1→0`)

## 1. Evaluation on Newly Added Planets (`N = 1,923` or exact count below)

               cohort  n_rows  n_pos              model     ap  roc_auc  P@20   R@20  P@50   R@50  brier_cal
newly_added_post_2018    2126     28  PHL_RuleA_HWC_Opt 0.9130   0.9991  0.85 0.6071  0.56 1.0000        NaN
newly_added_post_2018    2126     28 PHL_RuleB_Snapshot 0.9058   0.9964  1.00 0.7143  0.48 0.8571        NaN
newly_added_post_2018    2126     28      PHL_Rule_Cons 0.4794   0.9828  0.40 0.2857  0.26 0.4643        NaN
newly_added_post_2018    2126     28                 LR 0.5064   0.9878  0.60 0.4286  0.44 0.7857     0.0089
newly_added_post_2018    2126     28                 RF 0.8707   0.9979  0.85 0.6071  0.54 0.9643     0.0052
newly_added_post_2018    2126     28                XGB 0.8753   0.9982  0.85 0.6071  0.54 0.9643     0.0046

## 2. Evaluation on Previously Existing Planets (Reported Separately)

                     cohort  n_rows  n_pos              model     ap  roc_auc  P@20   R@20  P@50   R@50  brier_cal
existing_in_2018_relabelled    3473     42  PHL_RuleA_HWC_Opt 0.8047   0.9962  0.80 0.3810  0.76 0.9048        NaN
existing_in_2018_relabelled    3473     42 PHL_RuleB_Snapshot 0.9945   0.9999  1.00 0.4762  0.84 1.0000        NaN
existing_in_2018_relabelled    3473     42      PHL_Rule_Cons 0.3504   0.9734  0.40 0.1905  0.24 0.2857        NaN
existing_in_2018_relabelled    3473     42                 LR 0.4361   0.9892  0.50 0.2381  0.46 0.5476     0.0084
existing_in_2018_relabelled    3473     42                 RF 0.9275   0.9993  0.95 0.4524  0.80 0.9524     0.0039
existing_in_2018_relabelled    3473     42                XGB 0.9511   0.9995  0.95 0.4524  0.84 1.0000     0.0021

## 3. Label Changes Among Previously Existing Planets

- Gained (`0 → 1`): ['GJ 682 b', 'Kepler-155 c']
- Lost (`1 → 0`): ['tau Cet e', 'Kepler-438 b', 'GJ 682 c', 'Kepler-61 b', 'Kepler-1552 b', 'Kepler-298 d', 'GJ 3323 b', 'Kepler-1090 b', 'GJ 422 b', 'GJ 180 b']
