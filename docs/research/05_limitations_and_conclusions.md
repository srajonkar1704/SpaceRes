# 5. Limitations & Conclusions

> **Traceability:** Every conclusion below is bounded by [TRACEABILITY.md](TRACEABILITY.md) and separates pre-registered Stage 2 findings from historical `reports/`.

## 5.1 Methodological & Data Limitations

1. **Catalogue-derived proxy target:** `p_habitable` encodes PHL's published classification rules applied to catalogue estimates, not verified surface liquid water or life.
2. **Small positive sample & non-independent repeats:** The audited 2018 dataset contains `49` positives across `41` host systems (`28` new positives in the 2026-12-31 temporal cohort). Repeated CV splits and 30 active-learning seeds resample one underlying catalogue; Nadeau–Bengio corrections and host-block bootstraps account for this, but cannot create independent astronomical populations.
3. **Mixed mass provenance & missing error bars:** `pl_bmasse` silently mixes measured masses, RV `M sin i` lower bounds, upper limits, and mass-radius estimates; `pl_eqt`, `pl_insol`, and `st_age` lack NASA `err1/err2` columns.
4. **HWC snapshot evolution:** Between 2018 (`PHL-EC.csv`) and 2026-12-31 (`hwc.csv`), `12` overlapping planets changed binary labels (`2` gained, `10` lost) due to revised stellar/planetary parameters and HWC criteria updates, illustrating that `p_habitable` is a moving catalogue target.
5. **Prior work coverage:** Four of five named prior studies were inspected at abstract/preview depth; M. H. Habib (2026) was not located in public search.

## 5.2 Planned vs. Historical / Exploratory Separation

- **Historical (`reports/`, unmodified):** Evaluated LR on `matched_data.csv` (`2,587` rows, `29` pos) comparing environmental features vs. TSM, and ran active learning at equal *host-system* budgets (`71.0` vs. `65.8` planets) including starting-pool positives.
- **Post-hoc exploratory lead (excluded):** The data-inspected `pl_rade <= 2.5` + Earth-insolation rule (`AP ≈ 0.85` on `matched_data.csv`) was excluded from all Stage 2–3 benchmarks.
- **Pre-registered Stage 2 (`S2-1`–`S2-7`):** Frozen in `METHODOLOGY.md` before scoring and executed end-to-end on `3,465` rows (`49` pos) plus `2,126` post-2018 planets (`28` pos).

## 5.3 Plain-Language Conclusions

1. **Standard ML does not outperform PHL's published deterministic rules:** Across `10 × 5 × 4` nested CV, non-linear models (`XGBoost`, `Random Forest`) only approximate the deterministic PHL rules (using the same 7 rule-defining inputs) without statistically significant gains (`p_holm >= 0.568`), linear `Logistic Regression` is significantly *worse* (`p_holm <= 0.0178`), and external non-rule stellar context (`st_mass, st_met, st_age`) carries almost no signal (`AP = 0.079–0.144`).
2. **Prospective temporal validation favors the deterministic rules:** On `2,126` planets discovered after 2018, both `RuleA_HWC_Opt` (`AP = 0.9130`, `100%` Recall@50) and `RuleB_Snapshot` (`AP = 0.9058`, `100%` Precision@20) outperformed all frozen 2018-trained ML models (`0.506–0.875`).
3. **Rule superiority is clearest under missingness, non-borderline cases, and direct-error stability:** PHL rules require only core parameters (`pl_rade`/`pl_bmasse`, `pl_insol`, `st_teff`), beating ML on planets with missing auxiliary features (`0.860–0.862` vs. `0.418–0.802`) and exhibiting lower positive-class flip rates under direct catalogue errors (`1.5–2.8%` vs. `5.2–7.5%`).
4. **Uncertainty-based active learning is inferior to both greedy scoring and PHL rules for discovery:** At equal `250`-planet budgets, `Uncertainty` sampling finds only `10.47` new positives vs. `36.77` for `HighestScore` and `37.60–37.63` for `PHL_RuleA/B` (`0/30` wins, `p_holm = 0.0008`).
5. **TSM must remain decoupled as an observability score:** `~25%` of PHL-passing planets lack TSM (non-transiting RV targets), and TSM adds zero predictive signal (`ΔAP = +0.0004`) to `p_habitable`, serving strictly to rank transiting shortlists for spectroscopic follow-up.
