# s2_4_active_learning Active Learning Report (Equal Budget = 250 Planets)

- **Generated (UTC):** 2026-12-24T18:49:28.395606+00:00
- **Command:** `.sr/bin/python -m research.experiments.s2_4_active_learning`
- **Simulations:** 30 shared-pool seeds (`201..230`); 20% initial pool (`mean init positives = 9.83`).
- **Note:** All 30 simulations reuse one underlying catalogue (`audited_dataset.csv`), so CIs/p-values reflect split/seed consistency rather than independent catalogues.

## Final Discovery at 250 Planets Revealed (Newly Found Only)

    strategy  planets_revealed  newly_found_pos_mean  newly_found_pos_sd  newly_found_pos_sys_mean  systems_revealed_mean  systems_revealed_sd  cum_pos_incl_init_mean
   PHL_RuleB               250                37.633               0.718                    31.133                233.167                1.877                  47.467
   PHL_RuleA               250                37.600               0.724                    31.100                233.233                1.794                  47.433
HighestScore               250                36.767               1.223                    31.867                197.600                5.739                  46.600
 Uncertainty               250                10.467               2.776                    10.167                213.267                3.216                  20.300
      Random               250                 3.700               1.489                     3.667                241.400                2.990                  13.533

## Paired Strategy Comparisons (Newly Discovered Positives)

  strategy_a   strategy_b  mean_diff_new_pos  sd_diff_new_pos  median_diff_new_pos  boot_ci95_low  boot_ci95_high  mean_diff_new_pos_sys  wins_a  ties  wins_b  perm_p_raw  perm_p_holm
 Uncertainty       Random             6.7667           3.0364                  6.5         5.7000          7.8333                 6.5000      29     1       0      0.0001       0.0008
 Uncertainty HighestScore           -26.3000           3.5248                -25.5       -27.6000        -25.1000               -21.7000       0     0      30      0.0001       0.0008
 Uncertainty    PHL_RuleA           -27.1333           2.8856                -26.5       -28.1333        -26.1333               -20.9333       0     0      30      0.0001       0.0008
 Uncertainty    PHL_RuleB           -27.1667           2.9135                -26.5       -28.2000        -26.2000               -20.9667       0     0      30      0.0001       0.0008
HighestScore    PHL_RuleA            -0.8333           1.3667                 -1.0        -1.3000         -0.3333                 0.7667       6     0      24      0.0047       0.0078
HighestScore    PHL_RuleB            -0.8667           1.3830                 -1.0        -1.3333         -0.3667                 0.7333       6     0      24      0.0039       0.0078
   PHL_RuleA       Random            33.9000           1.6474                 34.0        33.3000         34.4667                27.4333      30     0       0      0.0001       0.0008
   PHL_RuleB       Random            33.9333           1.6386                 34.0        33.3333         34.5000                27.4667      30     0       0      0.0001       0.0008
