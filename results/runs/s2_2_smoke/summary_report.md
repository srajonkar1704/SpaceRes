# s2_2_smoke Report

- **Generated (UTC):** 2026-12-24T11:07:10.737341+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_2_primary_cv --smoke`
- **All-negative Brier baseline:** `0.014141`
- **Pre-registered Decision Verdict:** **`ML ADDS NOTHING`**

## Model Summary

             model  fold_ap_mean  fold_ap_sd  fold_r50_mean  pooled_ap  pooled_roc_auc  pooled_p50  pooled_r50  pooled_brier_cal  pooled_log_loss_cal  pooled_ece_cal  all_neg_brier
 PHL_RuleA_HWC_Opt        0.7119      0.1507         0.9378     0.6807          0.9858        0.72      0.7347            0.0440                  NaN             NaN         0.0141
PHL_RuleB_Snapshot        0.8496      0.1190         0.9378     0.8407          0.9891        0.80      0.8163            0.0413                  NaN             NaN         0.0141
     PHL_Rule_Cons        0.3497      0.1516         0.8867     0.3375          0.9663        0.24      0.2449            0.0424                  NaN             NaN         0.0141
     PHL_RuleA_Ecc        0.6974      0.1538         0.9378     0.6736          0.9856        0.72      0.7347            0.0441                  NaN             NaN         0.0141
                LR        0.4560      0.1406         0.8783     0.3767          0.9741        0.42      0.4286            0.0107               0.0389          0.0011         0.0141
                RF        0.7659      0.0785         1.0000     0.7319          0.9951        0.66      0.6735            0.0068               0.0220          0.0019         0.0141
               XGB        0.7392      0.1479         0.9489     0.7089          0.9930        0.68      0.6939            0.0069               0.0252          0.0013         0.0141

## Paired Statistical Tests (ML vs. PHL Rules)

ml_model           phl_rule  fold_delta_ap_mean  fold_delta_r50_mean  nb_t_stat  nb_p_raw  pooled_delta_ap  boot_ci_95_low  boot_ci_95_high  nb_p_holm
      LR  PHL_RuleA_HWC_Opt             -0.2559              -0.0595    -1.8751    0.0935          -0.3040         -0.4892          -0.1060     0.4677
      LR PHL_RuleB_Snapshot             -0.3936              -0.0595    -3.5425    0.0063          -0.4641         -0.5858          -0.3160     0.0377
      RF  PHL_RuleA_HWC_Opt              0.0540               0.0622     0.4756    0.6457           0.0513         -0.1156           0.2014     1.0000
      RF PHL_RuleB_Snapshot             -0.0837               0.0622    -1.0969    0.3012          -0.1088         -0.2098           0.0000     0.9036
     XGB  PHL_RuleA_HWC_Opt              0.0273               0.0111     0.2203    0.8306           0.0282         -0.1416           0.1948     1.0000
     XGB PHL_RuleB_Snapshot             -0.1104               0.0111    -1.5612    0.1529          -0.1318         -0.2462          -0.0195     0.6116
