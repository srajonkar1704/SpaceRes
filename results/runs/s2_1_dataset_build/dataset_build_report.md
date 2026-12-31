# S2-1 Audited Dataset Build Summary

- **Command:** `.sr/bin/python -m research.build_dataset`
- **Output CSV:** `results/runs/s2_1_dataset_build/audited_dataset.csv` (`sha256`: `c8231e17a8c54574334af7bbe55ca84dd81afdc7b10bc2137f1f6974927d6c6f`)
- **Rows:** 3465 (`p_habitable=1`: 49, `0`: 3416)
- **Unique `hostname`:** 2575; **Unique `group_id`:** 2572 (positive groups: 41)
- **TSM coverage (left join):** 2710/3465 total (34/49 positives)
- **Env-12 missingness check:** `{'pl_rade': 31, 'pl_bmasse': 20, 'pl_dens': 66, 'pl_eqt': 61, 'pl_insol': 59, 'pl_orbsmax': 13, 'pl_orbeccen': 130, 'st_teff': 46, 'st_lum': 49, 'st_met': 97, 'st_mass': 4, 'st_age': 258}`
