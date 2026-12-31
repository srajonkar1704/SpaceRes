# s2_2_primary_cv Report

- **Generated (UTC):** 2026-12-24T11:52:13.552230+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_2_primary_cv`
- **All-negative Brier baseline:** `0.014141`
- **Pre-registered Decision Verdict:** **`INCONCLUSIVE`**

## Model Summary

             model  fold_ap_mean  fold_ap_sd  fold_r50_mean  pooled_ap  pooled_roc_auc  pooled_p50  pooled_r50  pooled_brier_cal  pooled_log_loss_cal  pooled_ece_cal  all_neg_brier
 PHL_RuleA_HWC_Opt        0.7043      0.1331         0.9400     0.6807          0.9858        0.72      0.7347            0.0440                  NaN             NaN         0.0141
PHL_RuleB_Snapshot        0.8451      0.1113         0.9400     0.8407          0.9891        0.80      0.8163            0.0413                  NaN             NaN         0.0141
     PHL_Rule_Cons        0.3522      0.1088         0.8827     0.3375          0.9663        0.24      0.2449            0.0424                  NaN             NaN         0.0141
     PHL_RuleA_Ecc        0.6969      0.1338         0.9400     0.6736          0.9856        0.72      0.7347            0.0441                  NaN             NaN         0.0141
                LR        0.4490      0.1153         0.9083     0.4397          0.9548        0.52      0.5306            0.0103               0.0408          0.0024         0.0141
                RF        0.7978      0.1193         1.0000     0.7779          0.9964        0.68      0.6939            0.0057               0.0179          0.0004         0.0141
               XGB        0.8103      0.1308         0.9858     0.8169          0.9968        0.72      0.7347            0.0053               0.0181          0.0014         0.0141

## Paired Statistical Tests (ML vs. PHL Rules)

ml_model           phl_rule  fold_delta_ap_mean  fold_delta_r50_mean  nb_t_stat  nb_p_raw  pooled_delta_ap  boot_ci_95_low  boot_ci_95_high  nb_p_holm
      LR  PHL_RuleA_HWC_Opt             -0.2553              -0.0317    -3.0632    0.0036          -0.2410         -0.4167          -0.0500     0.0178
      LR PHL_RuleB_Snapshot             -0.3961              -0.0317    -5.6112    0.0000          -0.4010         -0.5283          -0.2420     0.0000
      RF  PHL_RuleA_HWC_Opt              0.0934               0.0600     1.2547    0.2156           0.0972         -0.0500           0.2466     0.6467
      RF PHL_RuleB_Snapshot             -0.0473               0.0600    -0.7266    0.4709          -0.0628         -0.1486           0.0395     0.9418
     XGB  PHL_RuleA_HWC_Opt              0.1060               0.0458     1.4925    0.1420           0.1363         -0.0070           0.2819     0.5680
     XGB PHL_RuleB_Snapshot             -0.0348               0.0458    -0.6188    0.5389          -0.0238         -0.1002           0.0654     0.9418
