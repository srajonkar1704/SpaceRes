# S2-6 Secondary TSM Shortlist Observability Report

- **Generated (UTC):** 2026-12-31T13:40:46.005730+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_6_tsm_shortlist`
- **Scope note:** `calculated_tsm` is strictly an atmospheric-observability metric for transiting planets (`2,710 / 3,465` total; `34 / 49` positives). Priority products (`score × TSM_percentile`) are **observability priority scores**, **NOT** probabilities of habitability.

## 1. Shortlist TSM Coverage & Distribution

               shortlist  n_shortlist  n_positives  n_with_tsm  tsm_coverage_pct  n_pos_with_tsm  tsm_median_all  tsm_iqr_all  tsm_median_pos  tsm_max_pos
              RuleA_pass           53           37          40             75.47              25           2.914        2.457           2.916       67.534
              RuleB_pass           44           39          33             75.00              29           3.690        4.156           3.690       67.534
 PHL_RuleA_HWC_Opt_Top50           50           36          38             76.00              25           2.914        2.599           2.916       67.534
PHL_RuleB_Snapshot_Top50           50           40          33             66.00              29           3.690        4.156           3.690       67.534
                LR_Top50           50           23          31             62.00              17           4.678       14.183           4.678       67.534
                RF_Top50           50           33          39             78.00              26           4.089        4.137           4.181       67.534
               XGB_Top50           50           37          40             80.00              29           3.692        3.614           3.694       67.534

## 2. Spearman Rank Correlation (Score vs `calculated_tsm` Among Transiting Planets)

             model  spearman_r_transiting_all  p_transiting_all  spearman_r_transiting_pos  p_transiting_pos
 PHL_RuleA_HWC_Opt                    -0.1026               0.0                    -0.1276            0.4721
PHL_RuleB_Snapshot                    -0.1025               0.0                     0.0539            0.7619
                LR                    -0.1976               0.0                     0.3494            0.0428
                RF                    -0.1381               0.0                     0.2868            0.1001
               XGB                    -0.5290               0.0                     0.2767            0.1132

## 3. Top-15 Transiting Observability-Priority Overlap (`RuleB × TSM_pct` vs `XGB × TSM_pct`): **13/15**

      pl_name    hostname  p_habitable  calculated_tsm  pl_tsm  tsm_percentile  score_PHL_RuleB_Snapshot  prob_cal_XGB  priority_PHL_RuleB_Snapshot  priority_XGB
   LHS 1140 b    LHS 1140            1         67.5342    67.5          0.9229                    0.9358        0.9508                       0.8636        0.8775
 TRAPPIST-1 e  TRAPPIST-1            1         20.1408    20.1          0.8439                    0.9840        0.9294                       0.8304        0.7843
      K2-18 b       K2-18            1         35.2603    35.3          0.8886                    0.9110        0.8988                       0.8095        0.7986
 TRAPPIST-1 d  TRAPPIST-1            1         25.8713    25.9          0.8657                    0.8937        0.9214                       0.7737        0.7976
 TRAPPIST-1 f  TRAPPIST-1            1         17.1393    17.1          0.8310                    0.9148        0.7869                       0.7602        0.6539
       K2-9 b        K2-9            1         26.6571    26.7          0.8683                    0.8706        0.7782                       0.7559        0.6757
 TRAPPIST-1 g  TRAPPIST-1            1         15.4066    15.4          0.8192                    0.8634        0.5877                       0.7073        0.4814
Kepler-1652 b Kepler-1652            1          6.0555     6.1          0.6369                    0.9466        0.9730                       0.6029        0.6197
Kepler-1540 b Kepler-1540            1          5.7043     5.7          0.6170                    0.9494        0.7230                       0.5858        0.4461
 Kepler-155 c  Kepler-155            0          5.8083     5.8          0.6247                    0.8870        0.7551                       0.5541        0.4717
 Kepler-296 f  Kepler-296            1          4.7131     4.7          0.5509                    0.9993        0.9727                       0.5506        0.5359
 Kepler-705 b  Kepler-705            1          4.8367     4.8          0.5605                    0.9664        0.7966                       0.5417        0.4465
 Kepler-296 e  Kepler-296            1          4.6784     4.7          0.5498                    0.8681        0.7697                       0.4773        0.4232
 Kepler-174 d  Kepler-174            1          3.6937     3.7          0.4572                    0.9517        0.5688                       0.4351        0.2600
  Kepler-22 b   Kepler-22            1          3.7235     3.7          0.4613                    0.9394        0.7264                       0.4333        0.3350
