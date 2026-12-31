# s2_3_smoke Feature-Group Ablation Report

- **Generated (UTC):** 2026-12-24T12:03:47.446892+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_3_ablations --smoke`
- **Reference `S2-2` dir:** `results/runs/s2_2_smoke`

## Ablation Summary

          ablation                                   circularity_note  n_features model  fold_ap_mean  fold_ap_sd  pooled_ap  pooled_roc_auc  pooled_p50  pooled_r50  pooled_brier_cal
        PHL-Core-7                        Direct PHL-rule inputs only           7    LR        0.2971      0.1156     0.2566          0.9380        0.28      0.2857            0.0120
        PHL-Core-7                        Direct PHL-rule inputs only           7    RF        0.7831      0.1105     0.7769          0.9951        0.74      0.7551            0.0063
        PHL-Core-7                        Direct PHL-rule inputs only           7   XGB        0.7635      0.1522     0.7596          0.9930        0.74      0.7551            0.0063
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3    LR        0.1670      0.0511     0.1471          0.9034        0.18      0.1837            0.0131
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3    RF        0.0926      0.0316     0.0759          0.8430        0.10      0.1020            0.0135
Non-Rule-Context-3   External stellar context only (outside PHL rule)           3   XGB        0.0966      0.0365     0.0778          0.8599        0.10      0.1020            0.0134
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10    LR        0.4545      0.1381     0.3800          0.9746        0.44      0.4490            0.0107
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10    RF        0.7593      0.1021     0.7522          0.9952        0.68      0.6939            0.0064
        No-Mass-11             Env-12 excluding pl_bmasse and pl_dens          10   XGB        0.7551      0.1235     0.7310          0.9942        0.72      0.7347            0.0063
        Env-12+TSM          Env-12 plus observability TSM & indicator          14    LR        0.4320      0.1287     0.3635          0.9733        0.46      0.4694            0.0108
        Env-12+TSM          Env-12 plus observability TSM & indicator          14    RF        0.7433      0.0663     0.7277          0.9953        0.66      0.6735            0.0069
        Env-12+TSM          Env-12 plus observability TSM & indicator          14   XGB        0.7392      0.1479     0.7089          0.9930        0.68      0.6939            0.0069
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15    LR        0.8403      0.0997     0.8255          0.9975        0.72      0.7347            0.0052
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15    RF        0.8380      0.1029     0.8263          0.9973        0.72      0.7347            0.0053
    Env-12+PHL_ESI POST-LABEL CIRCULARITY ABLATION (includes PHL ESI)          15   XGB        0.8541      0.1037     0.8215          0.9969        0.70      0.7143            0.0053

## Paired Statistical Tests (vs `PHL_RuleB_Snapshot` and `S2-2 Env-12`)

          ablation model  pooled_delta_ap_vs_RuleB  ci95_low_vs_RuleB  ci95_high_vs_RuleB  nb_p_raw_vs_RuleB  pooled_delta_ap_vs_Env12  ci95_low_vs_Env12  ci95_high_vs_Env12  nb_p_raw_vs_Env12  nb_p_holm_vs_RuleB  nb_p_holm_vs_Env12
        PHL-Core-7    LR                   -0.5842            -0.7088             -0.4543             0.0002                   -0.1201            -0.2321             -0.0362             0.0153              0.0021              0.1686
        PHL-Core-7    RF                   -0.0638            -0.1531              0.0152             0.2201                    0.0450            -0.0262              0.1263             0.7835              1.0000              1.0000
        PHL-Core-7   XGB                   -0.0811            -0.1822              0.0155             0.1617                    0.0507            -0.0190              0.1340             0.6520              1.0000              1.0000
Non-Rule-Context-3    LR                   -0.6936            -0.7937             -0.5697             0.0000                   -0.2295            -0.3185             -0.1099             0.0067              0.0000              0.0802
Non-Rule-Context-3    RF                   -0.7648            -0.8580             -0.6320             0.0000                   -0.6560            -0.7552             -0.5329             0.0000              0.0001              0.0000
Non-Rule-Context-3   XGB                   -0.7629            -0.8599             -0.6421             0.0000                   -0.6311            -0.7516             -0.4987             0.0001              0.0001              0.0009
        No-Mass-11    LR                   -0.4607            -0.5851             -0.3155             0.0063                    0.0033            -0.0111              0.0195             0.8601              0.0627              1.0000
        No-Mass-11    RF                   -0.0886            -0.1721              0.0156             0.3648                    0.0202            -0.0091              0.0572             0.8509              1.0000              1.0000
        No-Mass-11   XGB                   -0.1098            -0.2141              0.0052             0.1855                    0.0221            -0.0239              0.0966             0.6703              1.0000              1.0000
        Env-12+TSM    LR                   -0.4772            -0.5917             -0.3169             0.0031                   -0.0132            -0.0438              0.0154             0.1994              0.0342              1.0000
        Env-12+TSM    RF                   -0.1130            -0.2024             -0.0143             0.1714                   -0.0043            -0.0305              0.0223             0.4080              1.0000              1.0000
        Env-12+TSM   XGB                   -0.1318            -0.2462             -0.0195             0.1529                    0.0000             0.0000              0.0000             0.4717              1.0000              1.0000
    Env-12+PHL_ESI    LR                   -0.0152            -0.0973              0.0836             0.8910                    0.4489             0.3113              0.5690             0.0050              1.0000              0.0653
    Env-12+PHL_ESI    RF                   -0.0144            -0.0979              0.0801             0.8766                    0.0944             0.0338              0.1524             0.1781              1.0000              1.0000
    Env-12+PHL_ESI   XGB                   -0.0192            -0.0918              0.0743             0.9323                    0.1126            -0.0055              0.2250             0.0504              1.0000              0.5042
