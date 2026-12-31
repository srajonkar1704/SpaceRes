# SpaceRes Methodology (Pre-Registered Proposal)

> **Status:** `FROZEN` — Frozen on 2026-12-24 by `APPROVED STAGE 2` (`D-018`).
> Any modification requires a new entry in [DECISIONS.md](DECISIONS.md), explicit user approval, and tagging affected outputs as pre- or post-outcome change.

---

## 1. Primary Research Question & Hypotheses

- **Primary Question:** *Do machine learning and active learning on PHL habitability labels (`p_habitable`) add anything beyond PHL's published deterministic criteria?*
- **Target Interpretation:** `p_habitable` is a catalogue-derived proxy label, not verified habitability or evidence of life. No model output is a probability of actual habitability.
- **TSM Interpretation:** Transmission Spectroscopy Metric (TSM) is an atmospheric-observability score analysed strictly on candidate shortlists (§9), never as habitability evidence.

---

## 2. Dataset, Snapshot Provenance & Alias-Matching Protocol (`S2-1`)

To fix the selection bias and collision bugs identified in `S1-3` and `S1-5`:

1. **Primary Audited Dataset (`N ≈ 3,465`, `49` positives, `41` positive host systems):**
   - Built in `research/` (writing to `results/runs/s2_1_dataset_build/`, leaving `data/processed/` untouched) by joining `data/raw/PHL-EC.csv` (2018-era snapshot; 3,875 rows, 55 positives) with `ResDA/NASA_exoplanet_dataset.csv` (6,477 confirmed planets) using the 4-tier 1:1 matching hierarchy in [alias_matching_spec.md](../../results/runs/s1_3_matching_trace/alias_matching_spec.md):
     - Tier 1: exact `P. Name == pl_name`
     - Tier 2: normalized name (lowercase, strip spaces/hyphens/underscores/apostrophes)
     - Tier 3: PHL `P. Name Kepler` / `P. Name KOI`
     - Tier 4: curated `research/config/planet_aliases.csv` (only human-verified entries, if any)
   - **Always preserve `pl_name`, `phl_name`, and `hostname`**. Enforce `validate='one_to_one'` and log any physical cross-check flags (`period_rel_diff > 5%`, `rade_ratio` outside `[0.5, 2.0]`).
   - **Decouple TSM:** Attach `calculated_tsm` and `pl_tsm` from `data/processed/tsm_validated_candidates.csv` via a **LEFT JOIN on `pl_name`**, so non-transiting Radial Velocity positives (`Proxima Cen b`, `Ross 128 b`, `GJ 667 C c/e/f`, etc.) and incomplete auxiliary rows (`K2-18 b`, `Kepler-62 e/f`) are **retained**.
2. **Host-System Grouping (`group_id`):**
   - Normalize trailing binary/multi-star component suffixes (`A`/`B`/`C`/`AB`/`BC`, per `S1-5`) so multi-star pairs (`WASP-94 A/B`, `HD 133131 A/B`, `HD 41004 A/B`) cannot split across folds.
3. **Prior-Inspection Rule:**
   - The legacy 517-row test split (`S1-5`) is **not untouched** and is **retired** as a held-out test set. All primary evaluations use host-grouped repeated nested CV on the full audited dataset.
   - A secondary sensitivity check on legacy `data/processed/matched_data.csv` (`2,587` rows, `29` positives) may be reported for historical comparison only.

---

## 3. Published Deterministic PHL Rules (From `S1-7`)

Evaluated identically across all `N` rows using [phl_rule.py](../../research/phl_rule.py) (Kopparapu et al. 2013, *ApJ* 765, 131; Erratum 2013, *ApJ* 770, 82; PHL HWC `https://phl.upr.edu/hwc`):

- **Rule A (`hwc_optimistic`, Primary Published Standard):** `pl_rade <= 2.5` $R_\oplus$ **OR** `pl_bmasse <= 10.0` $M_\oplus$, within Optimistic HZ (Recent Venus to Early Mars), strict $T_{\text{eff}} \in [2600, 7200]\text{ K}$.
- **Rule B (`phl_ec_snapshot`, Snapshot-Era Standard):** `pl_rade <= 2.5` $R_\oplus$ within Optimistic HZ (Recent Venus to Early Mars), $T_{\text{eff}}$ clamped to $[2600, 7200]\text{ K}$.
- **Secondary Sensitivity Rules:** `hwc_conservative` (`R <= 1.6` OR `M <= 3.0` in Runaway–Maximum Greenhouse HZ) and eccentric mean-flux $\langle S_p \rangle = S_p / \sqrt{1 - e^2}$.
- **Edge-Case & Tie-Breaking:** Pre-specified in [phl_rule_spec.md](../../results/runs/s1_7_phl_rule_spec/phl_rule_spec.md) (`pl_insol` with `st_lum`/`pl_orbsmax` fallback; missing inputs rank last without dropping rows; within-tier ranking by log-flux HZ-midpoint distance $\Delta_{\text{HZ}}$; deterministic tie-break on `pl_name`).
- **Excluded:** Post-hoc exploratory rule (`pl_rade <= 2.5` ranked by Earth insolation) is **never** used.

---

## 4. Models, Feature Sets & Ablations (`S2-2`, `S2-3`)

### Models & Hyperparameter Grids (Tuned via Inner CV Optimizing Average Precision)
1. **Logistic Regression (`LR`):** `SimpleImputer(median)` → `StandardScaler` → `LogisticRegression(max_iter=3000, class_weight='balanced', solver='lbfgs')`; grid: `C ∈ {0.01, 0.1, 1.0, 10.0, 100.0}`.
2. **Random Forest (`RF`):** `SimpleImputer(median)` → `RandomForestClassifier(class_weight='balanced_subsample', random_state=seed)`; grid: `n_estimators ∈ {200, 500}`, `max_depth ∈ {4, 8, None}`, `min_samples_leaf ∈ {1, 3, 5}`.
3. **XGBoost (`XGB` — requires `xgboost` approval):** `SimpleImputer(median)` → `XGBClassifier(eval_metric='logloss', tree_method='hist', random_state=seed)`; grid: `n_estimators ∈ {100, 300}`, `max_depth ∈ {2, 4}`, `learning_rate ∈ {0.03, 0.1}`, `subsample ∈ {0.8, 1.0}`, `scale_pos_weight` fixed to training fold `n_neg / n_pos`.

### Feature Sets
- **Primary (`Env-12`):** `pl_rade, pl_bmasse, pl_dens, pl_eqt, pl_insol, pl_orbsmax, pl_orbeccen, st_teff, st_lum, st_met, st_mass, st_age`.
- **Ablations (`S2-3`):**
  1. `PHL-Core-7`: direct PHL-rule inputs (`pl_rade, pl_bmasse, pl_insol, st_teff, st_lum, pl_orbsmax, pl_orbeccen`).
  2. `Non-Rule-Context-3`: external stellar context only (`st_mass, st_met, st_age`).
  3. `No-Mass-11`: `Env-12` excluding `pl_bmasse` and `pl_dens` (avoids mixed `M sin i` / upper-limit / M-R estimates).
  4. `Env-12 + TSM` (with `calculated_tsm` + missing-TSM indicator; and transiting-only sub-analysis).
  5. `Env-12 + PHL ESI` (`P. ESI`, `P. Int ESI`, `P. Surf ESI` from `PHL-EC.csv` — explicitly labelled **post-label circularity ablation**).

---

## 5. Host-Star Grouped Repeated Nested Cross-Validation (`S2-2`)

- **Outer CV:** `R = 10` repeats × `K_outer = 5` folds of `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)` for `seed ∈ {101, 102, ..., 110}`, grouped by `group_id` (`50` outer evaluation folds total).
- **Positive-count guard:** `S1-5` verified `9–10` positives per 5-fold outer split on the 3,465-row dataset (`5–10` positive hosts). Inner CV uses `K_inner = 4` `StratifiedGroupKFold` (automatically falling back to `K_inner = 3`, logged, if any inner training fold has `< 4` positive hosts).
- **Strict fold isolation:** Imputation, scaling, hyperparameter grid search, and **inner-OOF sigmoid calibration** (`LogisticRegression(class_weight=None)` on inner OOF decision/logit scores) are fitted **exclusively inside each outer training fold**.

---

## 6. Metrics, Statistical Tests & Decision Criteria (`S2-2`)

### Metrics
- **Primary:** **Average Precision (PR-AUC)** (`average_precision_score`).
- **Secondary:** **Precision@K** and **Recall@K** (`K ∈ {10, 20, 50, 100}`), **ROC-AUC**, **Brier Score** (raw & calibrated vs. all-negative baseline), **Log Loss**, and **Expected Calibration Error (ECE, 5 quantile bins)**.

### Statistical Inference (Respecting Grouping & Non-Independence)
- **Confidence Intervals:** **Host-system stratified block bootstrap** (`B = 2,000` resamples of `group_id`, preserving within-system correlation) on pooled/repeat-averaged outer OOF predictions.
- **Paired Hypothesis Tests:** Because the `R = 10` repeats share the same underlying dataset, standard paired tests over-count effective sample size. We use the **Nadeau & Bengio (2003) corrected resampled t-test** across the `50` outer folds (`df = 49`, variance correction $\frac{1}{n_{\text{folds}}} + \frac{n_{\text{test}}}{n_{\text{train}}}$) alongside the 95% host-bootstrap CI for $\Delta\text{AP} = \text{AP}_{\text{ML}} - \text{AP}_{\text{Rule}}$.
- **Multiple-Comparison Correction:** **Holm–Bonferroni** family-wise error correction across the 6 primary comparisons (`3 ML models × 2 PHL rules`), and separately across `S2-3` ablations.

### Pre-Registered Decision Rule (Frozen Before Running)
- **"ML adds something":** At least one ML model beats **both** Rule A (`hwc_optimistic`) and Rule B (`phl_ec_snapshot`) with Holm-adjusted `p < 0.05`, 95% host-bootstrap CI of $\Delta\text{AP}$ strictly `> 0`, **and** practical effect $\Delta\text{AP} \ge +0.03$ (or $\Delta\text{Recall@50} \ge +0.05$) without worse calibrated Brier score.
- **"ML adds nothing":** No ML model achieves $\Delta\text{AP} \ge +0.03$ over the best published PHL rule **and** the upper bound of the 95% host-bootstrap CI for $\Delta\text{AP}$ is `< +0.05`.
- **"Inconclusive":** Any intermediate outcome (e.g., $\Delta\text{AP} \ge +0.03$ with Holm `p >= 0.05` or CI crossing 0; or ML beats Rule A only due to Rule A's strict $T_{\text{eff}}/M$ cutoffs while failing to beat Rule B).

---

## 7. Active Learning Protocol (`S2-4`)

- **Equal Budget in Planets Revealed:** `10` acquisition rounds × `25` planets/round = **`250` planets revealed** per simulation (exact equality in planets revealed across all strategies; **host systems revealed** is also logged and reported).
- **Shared Starting Pool:** `30` paired seeds (`seed ∈ {201..230}`). For each seed, `StratifiedGroupKFold(5, shuffle=True, random_state=seed)` (grouped by `group_id`, requiring `>= 3` positive hosts in the initial 20% pool) defines the **identical starting labeled pool** and unlabeled pool for all 4 strategies.
- **4 Strategies:**
  1. `Random` (uniform over unlabeled planets)
  2. `Uncertainty` (`Env-12` LR: $1 - 2|p - 0.5|$)
  3. `Highest-Score-First` (`Env-12` LR: $p$)
  4. `PHL-Rule-Based` (ranking by `Rule A` `rule_score`, and `Rule B` as sensitivity)
- **Primary Metric:** **Newly discovered positives** (`newly_found_positives`, **strictly excluding** starting-pool positives) at budgets `50, 100, 150, 200, 250` planets (plus newly discovered positive host systems).
- **Statistical Comparison:** Paired differences across the 30 shared-pool seeds evaluated via 95% bootstrap CIs and paired sign-flip permutation / Nadeau–Bengio tests with **Holm–Bonferroni** correction across pairwise contrasts (`Uncertainty vs Random`, `Uncertainty vs Highest-Score`, `Uncertainty vs Rule-Based`), explicitly noting that the 30 runs reuse one underlying catalogue.

---

## 8. Borderline, Missing-Value & Error-Resampling Analysis (`S2-5`)

- **Pre-defined "Borderline" Subset (frozen before scoring):** Planets meeting any of:
  1. Flux within $\pm 15\%$ in $\log_{10}$ space (or ratio $\in [0.85, 1.15]$) of either Optimistic HZ edge ($S_{\text{Recent Venus}}$ or $S_{\text{Early Mars}}$).
  2. Radius $\in [2.0, 3.0]\,R_\oplus$ or mass $\in [8.0, 12.0]\,M_\oplus$.
  3. Stellar $T_{\text{eff}} \notin [2600, 7200]\text{ K}$.
- **Missing-Value Subset:** Records with $\ge 1$ missing feature in `Env-12` vs. complete-case records.
- **Catalogue Error Resampling (`M = 200` Monte Carlo draws per planet):**
  - **Asymmetric errors** (`err1 != |err2|`): two-piece (split) normal — draw $u \sim \text{Uniform}(0,1)$; if $u < 0.5$ draw $|Z|\cdot\text{err2}$ (negative), else $|Z|\cdot\text{err1}$ (positive), with physical positivity clamping ($>0$ for radius, mass, density, semi-major axis, $T_{\text{eff}}$; $[0, 1)$ for eccentricity).
  - **Symmetric errors:** $\mathcal{N}(0, \sigma^2)$.
  - **One-sided errors** (`st_lum` has 6 rows): mirror the available error magnitude.
  - **Missing error bars** (incl. `pl_eqt`, `pl_insol`, `st_age`, and M-R mass estimates): hold fixed in primary draw; run a secondary flux-propagation draw where `pl_insol` is recomputed from resampled `st_lum`, `pl_orbsmax`, and `pl_orbeccen`.
  - Report flip rate (fraction of draws changing binary decision / Top-50 membership) and AP/rank stability for both PHL rules and ML models.

---

## 9. Secondary Analyses (`S2-6`, `S2-7`)

- **TSM Shortlist Analysis (`S2-6`):** Evaluate `calculated_tsm` / `pl_tsm` strictly on transiting shortlisted candidates (e.g., Top-50 / `rule_pass == 1`), reporting TSM coverage, Spearman rank correlation with ML/rule scores, and `score × TSM_percentile` explicitly labeled as an **observability priority score** (never a probability).
- **Optional Temporal Evaluation (`S2-7`):** If a dated newer PHL/HWC snapshot is explicitly approved for download, evaluate frozen `S2-2` models and PHL rules on **newly added planets only**, reporting planets with changed criteria/labels separately. Otherwise formally skip.

---

## 10. Dependencies, Unit Tests & Compute Estimate

- **Dependencies:** All required packages except `xgboost` are already installed in `.sr` (`Python 3.14.4`). Installing `xgboost` requires explicit user approval before Stage 2 (`S2-1`).
- **Unit tests (`research/tests/`, run before `S2-2`):** `test_matching.py` (4-tier matching, 1:1 collision rejection, physical mismatch flags), `test_phl_rule.py` (HZ/size/Teff/eccentricity/missing/tie boundaries), `test_group_splits.py` (zero `group_id` overlap across all outer/inner folds and AL pools).
- **Compute Estimate (CPU, single workstation):**
  - Smoke tests (`S2-2`–`S2-5`, 2 repeats × 2 folds or 3 AL seeds): **< 45 seconds** each.
  - `S2-2` full (`10 × 5 × 4` nested CV, LR + RF + XGBoost): **~6–10 minutes**.
  - `S2-3` ablations (`5` feature sets): **~8–12 minutes**.
  - `S2-4` active learning (`30` seeds × `4` strategies × `10` rounds): **~2–4 minutes**.
  - `S2-5` robustness + `M = 200` MC error resampling: **~2–3 minutes**.
  - **Total Stage 2 compute:** **~20–30 minutes** on CPU.
