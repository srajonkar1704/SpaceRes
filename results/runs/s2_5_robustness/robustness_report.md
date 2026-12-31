# s2_5_robustness Borderline, Missing-Value & Error-Resampling Report

- **Generated (UTC):** 2026-12-31T13:35:47.792296+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_5_robustness`
- **Borderline planets:** 1105/3465 (`24` positives); **Missing >= 1 Env-12:** 365/3465 (`17` positives).
- **Monte Carlo draws:** `M = 200` per mode (`direct_errors_only` and `flux_propagated`).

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
direct_errors_only  PHL_RuleA_HWC_Opt      0.6807      0.6836    0.0120         0.0003         0.0151                0.0009              0.9656
direct_errors_only PHL_RuleB_Snapshot      0.8407      0.7992    0.0235         0.0010         0.0277                0.0032              0.9005
direct_errors_only                 LR      0.3991      0.3833    0.0196         0.0017         0.0748                0.0020              0.7268
direct_errors_only                 RF      0.7438      0.7301    0.0135         0.0018         0.0517                0.0048              0.8949
direct_errors_only                XGB      0.8241      0.7923    0.0166         0.0016         0.0516                0.0046              0.8875
   flux_propagated  PHL_RuleA_HWC_Opt      0.6807      0.6070    0.0403         0.0048         0.1234                0.0090              0.6959
   flux_propagated PHL_RuleB_Snapshot      0.8407      0.7047    0.0469         0.0040         0.1297                0.0069              0.6274
   flux_propagated                 LR      0.3991      0.3821    0.0175         0.0018         0.0796                0.0021              0.7310
   flux_propagated                 RF      0.7438      0.7083    0.0265         0.0040         0.1262                0.0072              0.7702
   flux_propagated                XGB      0.8241      0.7741    0.0319         0.0042         0.1017                0.0086              0.7010
