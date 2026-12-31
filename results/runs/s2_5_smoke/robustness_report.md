# s2_5_smoke Borderline, Missing-Value & Error-Resampling Report

- **Generated (UTC):** 2026-12-31T13:34:10.883546+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_5_robustness --smoke`
- **Borderline planets:** 1105/3465 (`24` positives); **Missing >= 1 Env-12:** 365/3465 (`17` positives).
- **Monte Carlo draws:** `M = 20` per mode (`direct_errors_only` and `flux_propagated`).

## 1. Performance by Pre-Defined Subset (`S2-2` Pooled OOF)

        subset  n_rows  n_pos              model     ap  roc_auc
           All    3465     49  PHL_RuleA_HWC_Opt 0.6807   0.9858
           All    3465     49 PHL_RuleB_Snapshot 0.8407   0.9891
           All    3465     49                 LR 0.4397   0.9548
           All    3465     49                 RF 0.7779   0.9964
           All    3465     49                XGB 0.8169   0.9968
    Borderline    1105     24  PHL_RuleA_HWC_Opt 0.5454   0.9773
    Borderline    1105     24 PHL_RuleB_Snapshot 0.7828   0.9828
    Borderline    1105     24                 LR 0.4567   0.9822
    Borderline    1105     24                 RF 0.6428   0.9914
    Borderline    1105     24                XGB 0.7833   0.9939
Non-Borderline    2360     25  PHL_RuleA_HWC_Opt 0.9143   0.9941
Non-Borderline    2360     25 PHL_RuleB_Snapshot 0.9145   0.9942
Non-Borderline    2360     25                 LR 0.4810   0.9377
Non-Borderline    2360     25                 RF 0.8697   0.9985
Non-Borderline    2360     25                XGB 0.8671   0.9984
    Missing>=1     365     17  PHL_RuleA_HWC_Opt 0.8618   0.9817
    Missing>=1     365     17 PHL_RuleB_Snapshot 0.8597   0.9828
    Missing>=1     365     17                 LR 0.4180   0.8923
    Missing>=1     365     17                 RF 0.8016   0.9894
    Missing>=1     365     17                XGB 0.7777   0.9894
 Complete-Case    3100     32  PHL_RuleA_HWC_Opt 0.6136   0.9876
 Complete-Case    3100     32 PHL_RuleB_Snapshot 0.8432   0.9918
 Complete-Case    3100     32                 LR 0.4968   0.9885
 Complete-Case    3100     32                 RF 0.7796   0.9975
 Complete-Case    3100     32                XGB 0.8661   0.9982

## 2. Catalogue Error-Resampling Stability

              mode              model  nominal_ap  mc_ap_mean  mc_ap_sd  flip_rate_all  flip_rate_pos  flip_rate_borderline  top50_jaccard_mean
direct_errors_only  PHL_RuleA_HWC_Opt      0.6807      0.6834    0.0147         0.0004         0.0173                0.0010              0.9575
direct_errors_only PHL_RuleB_Snapshot      0.8407      0.7910    0.0311         0.0012         0.0286                0.0037              0.8841
direct_errors_only                 LR      0.3991      0.3802    0.0242         0.0017         0.0765                0.0022              0.7266
direct_errors_only                 RF      0.7438      0.7305    0.0149         0.0017         0.0520                0.0046              0.9037
direct_errors_only                XGB      0.8241      0.7934    0.0219         0.0018         0.0551                0.0051              0.8875
   flux_propagated  PHL_RuleA_HWC_Opt      0.6807      0.6174    0.0483         0.0047         0.1143                0.0086              0.7119
   flux_propagated PHL_RuleB_Snapshot      0.8407      0.7188    0.0505         0.0038         0.1194                0.0063              0.6435
   flux_propagated                 LR      0.3991      0.3855    0.0172         0.0015         0.0633                0.0022              0.7357
   flux_propagated                 RF      0.7438      0.7174    0.0301         0.0037         0.1071                0.0068              0.7824
   flux_propagated                XGB      0.8241      0.7831    0.0285         0.0038         0.0918                0.0080              0.7276
