# s2_3_ablations Feature-Group Ablation Report

- **Generated (UTC):** 2026-12-24T15:40:30.642523+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_3_ablations`
- **Reference `S2-2` dir:** `results/runs/s2_2_primary_cv`

## Ablation Summary

          ablation                                   circularity_note  n_features model  fold_ap_mean  fold_ap_sd  pooled_ap  pooled_roc_auc  pooled_p50  pooled_r50  pooled_brier_cal
        PHL-Core-7                        Direct PHL-rule inputs only           7    LR        0.4500      0.1233     0.4231          0.9840        0.42      0.4286            0.0106
        PHL-Core-7                        Direct PHL-rule inputs only           7    RF        0.8448      0.1087     0.8392          0.9971        0.72      0.7347            0.0051
        PHL-Core-7                        Direct PHL-rule inputs only           7   XGB        0.8833      0.0955     0.8897          0.9976        0.78      0.7959            0.0040
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3    LR        0.1826      0.0805     0.1441          0.9057        0.16      0.1633            0.0131
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3    RF        0.0937      0.0319     0.0785          0.8386        0.10      0.1020            0.0134
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3   XGB        0.0993      0.0352     0.0808          0.8593        0.08      0.0816            0.0134
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10    LR        0.4526      0.1230     0.4399          0.9552        0.48      0.4898            0.0103
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10    RF        0.8067      0.1188     0.8022          0.9970        0.74      0.7551            0.0054
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10   XGB        0.8344      0.1337     0.8489          0.9975        0.76      0.7755            0.0047
        Env-12+TSM          Env-12 plus observability TSM & indicator          14    LR        0.4164      0.1130     0.3926          0.9501        0.48      0.4898            0.0107
        Env-12+TSM          Env-12 plus observability TSM & indicator          14    RF        0.7799      0.1170     0.7606          0.9963        0.64      0.6531            0.0059
        Env-12+TSM          Env-12 plus observability TSM & indicator          14   XGB        0.8053      0.1376     0.8174          0.9968        0.74      0.7551            0.0052
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15    LR        0.8156      0.0999     0.8170          0.9967        0.74      0.7551            0.0053
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15    RF        0.8773      0.0934     0.8669          0.9982        0.76      0.7755            0.0041
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15   XGB        0.9313      0.0803     0.9210          0.9991        0.88      0.8980            0.0024

## Paired Statistical Tests (vs `PHL_RuleB_Snapshot` and `S2-2 Env-12`)

          ablation model  pooled_delta_ap_vs_RuleB  ci95_low_vs_RuleB  ci95_high_vs_RuleB  nb_p_raw_vs_RuleB  pooled_delta_ap_vs_Env12  ci95_low_vs_Env12  ci95_high_vs_Env12  nb_p_raw_vs_Env12  nb_p_holm_vs_RuleB  nb_p_holm_vs_Env12
        PHL-Core-7    LR                   -0.4177            -0.5365             -0.2952             0.0000                   -0.0166            -0.1442              0.0953             0.9867                 0.0              1.0000
        PHL-Core-7    RF                   -0.0016            -0.0774              0.0774             0.9956                    0.0612            -0.0152              0.1406             0.3044                 1.0              1.0000
        PHL-Core-7   XGB                    0.0490            -0.0019              0.1117             0.3586                    0.0727             0.0239              0.1290             0.0700                 1.0              0.6302
Non-Rule-Context-3    LR                   -0.6966            -0.7913             -0.5629             0.0000                   -0.2956            -0.4312             -0.1441             0.0003                 0.0              0.0037
Non-Rule-Context-3    RF                   -0.7622            -0.8545             -0.6364             0.0000                   -0.6994            -0.8071             -0.5733             0.0000                 0.0              0.0000
Non-Rule-Context-3   XGB                   -0.7599            -0.8501             -0.6345             0.0000                   -0.7361            -0.8374             -0.6061             0.0000                 0.0              0.0000
        No-Mass-11    LR                   -0.4009            -0.5241             -0.2443             0.0000                    0.0002            -0.0213              0.0238             0.8745                 0.0              1.0000
        No-Mass-11    RF                   -0.0386            -0.1227              0.0625             0.5372                    0.0243            -0.0073              0.0600             0.7348                 1.0              1.0000
        No-Mass-11   XGB                    0.0082            -0.0625              0.0917             0.8503                    0.0320             0.0023              0.0719             0.4051                 1.0              1.0000
        Env-12+TSM    LR                   -0.4481            -0.5672             -0.2868             0.0000                   -0.0471            -0.0948             -0.0017             0.3347                 0.0              1.0000
        Env-12+TSM    RF                   -0.0801            -0.1639              0.0239             0.3134                   -0.0173            -0.0411              0.0069             0.4970                 1.0              1.0000
        Env-12+TSM   XGB                   -0.0233            -0.1001              0.0631             0.4901                    0.0004            -0.0192              0.0206             0.8419                 1.0              1.0000
    Env-12+PHL_ESI    LR                   -0.0237            -0.1410              0.1204             0.6519                    0.3773             0.2505              0.4804             0.0000                 1.0              0.0000
    Env-12+PHL_ESI    RF                    0.0261            -0.0545              0.1291             0.5740                    0.0890             0.0315              0.1531             0.0123                 1.0              0.1358
    Env-12+PHL_ESI   XGB                    0.0803            -0.0017              0.1848             0.1129                    0.1040             0.0309              0.1899             0.0149                 1.0              0.1485
