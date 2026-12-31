# s2_4_smoke Active Learning Report (Equal Budget = 250 Planets)

- **Generated (UTC):** 2026-12-24T18:45:13.475624+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_4_active_learning --smoke`
- **Simulations:** 3 shared-pool seeds (`201..203`); 20% initial pool (`mean init positives = 10.00`).
- **Note:** All 3 simulations reuse one underlying catalogue (`audited_dataset.csv`), so CIs/p-values reflect split/seed consistency rather than independent catalogues.

## Final Discovery at 250 Planets Revealed (Newly Found Only)

    strategy  planets_revealed  newly_found_pos_mean  newly_found_pos_sd  newly_found_pos_sys_mean  systems_revealed_mean  systems_revealed_sd  cum_pos_incl_init_mean
   PHL_RuleA               250                37.667               0.577                    30.667                232.333                1.155                  47.667
   PHL_RuleB               250                37.667               0.577                    30.667                232.333                1.155                  47.667
HighestScore               250                37.000               1.732                    31.333                193.000                6.245                  47.000
 Uncertainty               250                 9.667               4.041                     9.333                210.333                0.577                  19.667
      Random               250                 3.667               1.528                     3.667                241.667                1.528                  13.667

## Paired Strategy Comparisons (Newly Discovered Positives)

  strategy_a   strategy_b  mean_diff_new_pos  sd_diff_new_pos  median_diff_new_pos  boot_ci95_low  boot_ci95_high  mean_diff_new_pos_sys  wins_a  ties  wins_b  perm_p_raw  perm_p_holm
 Uncertainty       Random             6.0000           2.6458                  7.0            3.0             8.0                 5.6667       3     0       0      0.2528          1.0
 Uncertainty HighestScore           -27.3333           5.7735                -24.0          -34.0           -24.0               -22.0000       0     0       3      0.2528          1.0
 Uncertainty    PHL_RuleA           -28.0000           4.3589                -26.0          -33.0           -25.0               -21.3333       0     0       3      0.2528          1.0
 Uncertainty    PHL_RuleB           -28.0000           4.3589                -26.0          -33.0           -25.0               -21.3333       0     0       3      0.2528          1.0
HighestScore    PHL_RuleA            -0.6667           1.5275                 -1.0           -2.0             1.0                 0.6667       1     0       2      0.7426          1.0
HighestScore    PHL_RuleB            -0.6667           1.5275                 -1.0           -2.0             1.0                 0.6667       1     0       2      0.7426          1.0
   PHL_RuleA       Random            34.0000           1.7321                 33.0           33.0            36.0                27.0000       3     0       0      0.2528          1.0
   PHL_RuleB       Random            34.0000           1.7321                 33.0           33.0            36.0                27.0000       3     0       0      0.2528          1.0
