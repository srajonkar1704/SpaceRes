# SpaceRes Workflow & Task Plan

> **Source of truth:** What is done, what is in progress, what is next, and session handoff.
> **Rule:** Work on one task at a time. Only explicit user reply `APPROVED <task ID>` sets status to `COMPLETED`. A new stage requires `APPROVED STAGE <n>`.

## Status Values

`NOT STARTED` · `IN PROGRESS` · `BLOCKED` · `REQUIRES APPROVAL` · `COMPLETED`

## Handoff

- **Last task:** `S3-3` (`COMPLETED` — all tests, SHA-256 checks, `requirements.txt` refresh, and explicit commit/push on `experiments/final_touches` completed)
- **State:** `COMPLETED` — Stage 0–3 complete
- **Next task:** None (awaiting any new user instructions)
- **Open questions:** None
- **Branch / commit:** `experiments/final_touches` (pushed to `origin/experiments/final_touches`)

---

## Stage 0: Bootstrap (Persistent Documentation)

| ID | Title | Status |
|---|---|---|
| `S0-0` | Read-only repo scan, `WORKFLOW.md`, user-directed path & branch alignment | `COMPLETED` |
| `S0-1` | Create remaining persistent docs | `COMPLETED` |

### `S0-1` — Create persistent documentation
- **Goal:** Create `AGENTS.md` (<12,000 bytes), `docs/agent/CONTEXT.md`, `docs/agent/METHODOLOGY.md` (draft stub marked `NOT FROZEN`), `docs/agent/DECISIONS.md` (append-only, seeded with initial project scope decisions including using existing branch `experiments/final_touches`, ignoring `backend/` & `frontend/`, keeping `data/raw/` out of `.gitignore`, updating legacy R script paths, and allowing web research without dataset downloads), and `docs/agent/EXPERIMENTS.md` (append-only, empty table ready for Stage 1 runs). Continue working on the existing branch `experiments/final_touches`.
- **Dependencies:** `APPROVED S0-0`.
- **Inputs:** Repo state verified in `S0-0`; user instructions from Stage 0 review.
- **Outputs:** `AGENTS.md`, `docs/agent/CONTEXT.md`, `docs/agent/METHODOLOGY.md`, `docs/agent/DECISIONS.md`, `docs/agent/EXPERIMENTS.md`; updated `docs/agent/WORKFLOW.md`.
- **Acceptance checks:**
  - `AGENTS.md` is strictly under 12,000 bytes and contains only rules (approval/task control, code/Git, integrity) and pointers to `docs/agent/*.md`.
  - No fact is duplicated across docs ("one fact, one home").
  - `git status` shows only intended files; `data/raw/` is never staged and not added to `.gitignore`; `backend/` and `frontend/` are ignored.
  - Working branch remains `experiments/final_touches` (already created by user); `main` is untouched.
- **Status:** `COMPLETED`

### GATE 0 → Stage 1
- **Required approval:** Explicit user reply `APPROVED STAGE 1` (granted 2026-12-24, `D-009`).

---

## Stage 1: Audit (No Model Comparisons)

> **Stage rule:** No new ML model comparisons or tuning. Only audit, inspection, reproduction of existing outputs in isolated run folders, specification of the published PHL rule, literature check (web research allowed; **no dataset downloads**), and methodology proposal.

### `S1-1` — Inventory, checksums, and environment audit
- **Goal:** Record SHA-256 checksums, row/column counts, target counts, and file timestamps for all raw and processed CSVs, saved models, and key outputs; inspect `.sr` Python package versions (read-only) and `ResDA/renv.lock` R package versions; review/refine root `requirements.txt` (without installing new packages unless approved).
- **Dependencies:** `APPROVED S0-1` and separate `APPROVED STAGE 1`.
- **Inputs:** `data/raw/PHL-EC.csv`, `data/processed/*.csv`, `ResDA/NASA_exoplanet_dataset.csv`, `ResDA/renv.lock`, `results/`, `notebook/saved_models/`, root `requirements.txt`, `.sr/`.
- **Outputs:** `research/audit/s1_1_inventory.py`, `results/runs/s1_1_inventory/` (manifest, dataset summary, environment JSON, proposed minimal requirements, report, run metadata/log), updates to `CONTEXT.md` & `EXPERIMENTS.md`.
- **Acceptance checks:**
  - Every data file and saved model has SHA-256, size, row/column count, and label distribution verified by script/command.
  - Exact Python version and installed packages in `.sr` recorded (including whether `scikit-learn`, `xgboost`, `pytest`, `scipy` are present).
  - R version and key packages in `ResDA/renv.lock` recorded.
  - No project file, data file, or environment modified.
- **Status:** `COMPLETED`

### `S1-2` — PHL catalogue audit (release date, labels, columns)
- **Goal:** Determine the approximate release/snapshot date of `data/raw/PHL-EC.csv`, verify exact coding and definitions of `P. Habitable` (`p_habitable`), `P. Habitable Class`, `P. Zone Class`, `P. Mass Class`, `P. Composition Class`, Earth Similarity columns (`P. ESI`, `P. Int ESI`, `P. Surf ESI`), `S. Hab Zone Min/Max`, and check for discrepancies (e.g. `p_habitable == 1` vs `p_habitable_class == "non-habitable"`, duplicate names, missingness, `st_lum` vs `S. Luminosity (SU)` scale). Compare snapshot-era PHL criteria against current published PHL HWC criteria (web/docs lookup; no dataset download).
- **Dependencies:** `APPROVED S1-1`.
- **Inputs:** `data/raw/PHL-EC.csv`, `data/processed/exoplanet_model_dataset.csv`, `PHL_Exoplanet_EDA_Record.md`, `eda_observations.md`, published PHL HWC documentation.
- **Outputs:** Audit report in `results/runs/s1_2_phl_audit/` (plus read-only script in `research/audit/`), summary updates in `CONTEXT.md`.
- **Acceptance checks:**
  - Exact cross-tabulations of `P. Habitable` vs class columns produced by script.
  - List of all 55 positive planets with key physical/HZ/ESI fields and anomalies.
  - `st_lum` unit/log10 scale confirmed quantitatively against `S. Luminosity (SU)` and Stefan-Boltzmann check.
  - Snapshot date range established (e.g., max `P. Disc. Year` + header/format clues; mark `UNVERIFIED` if exact date cannot be proven).
  - Explicit comparison of snapshot-era vs current PHL criteria with URLs/citations.
- **Status:** `COMPLETED`

### `S1-3` — Matching pipeline & lost positives trace
- **Goal:** Trace every single one of the 55 PHL positives (and summary counts of negatives) step-by-step from `data/raw/PHL-EC.csv` → NASA `pscomppars` snapshot (`ResDA/NASA_exoplanet_dataset.csv` and `data/processed/tsm_validated_candidates.csv`) → `data/processed/exoplanet_model_dataset.csv` (49 positives) → `data/processed/matched_data.csv` (29 positives), recording the exact reason each planet was dropped or retained. Check for normalized-name collisions and false matches. Propose a name-and-alias matching specification (using `P. Name`, `P. Name Kepler`, `P. Name KOI`, NASA `pl_name`, and explicit alias table) with false-match checks.
- **Dependencies:** `APPROVED S1-2`.
- **Inputs:** `data/raw/PHL-EC.csv`, `ResDA/NASA_exoplanet_dataset.csv`, `data/processed/tsm_validated_candidates.csv`, `data/processed/exoplanet_model_dataset.csv`, `data/processed/matched_data.csv`, `ResDA/04_tsm_analysis.R`, `notebook/01_baseline_model.ipynb`.
- **Outputs:** Per-positive trace CSV + summary report in `results/runs/s1_3_matching_trace/`, proposed alias-matching spec (not yet applied to rewrite existing data), unit-test plan for matching.
- **Acceptance checks:**
  - All 55 PHL positives accounted for (55 = 49 + 6; 49 = 29 + 20) with specific drop cause per planet.
  - Exploratory lead verified or rejected: whether all 49 positives in `exoplanet_model_dataset.csv` have non-missing radius, mass, insolation, and stellar temperature.
  - Duplicate normalized names and potential false matches listed explicitly.
  - Note on `exoplanet_model_dataset.csv` lacking `pl_name` (only `hostname`) and how that impacts traceability.
  - Proposed alias-matching design handles 1:1 checks, collision rejection, and audit logging.
- **Status:** `COMPLETED`

### `S1-4` — Missing, limit, minimum-mass, and estimated values audit
- **Goal:** Separate true measured values from upper/lower limits (`pl_bmasselim`, `pl_radelim`, `pl_tsmlim`, etc.), minimum masses (`M sin i`), imputed/calculated/composite estimates in `pscomppars` (`ResDA/NASA_exoplanet_dataset.csv`, `data/processed/tsm_validated_candidates.csv`) and `data/raw/PHL-EC.csv`. Quantify missingness and error-column availability (`err1`/`err2`, asymmetric vs symmetric vs missing errors) overall and by class.
- **Dependencies:** `APPROVED S1-3`.
- **Inputs:** `data/raw/PHL-EC.csv`, `ResDA/NASA_exoplanet_dataset.csv`, `data/processed/tsm_validated_candidates.csv`, `data/processed/exoplanet_model_dataset.csv`, `data/processed/matched_data.csv`.
- **Outputs:** Missingness, limit-flag, and uncertainty-availability tables + report in `results/runs/s1_4_data_quality/`.
- **Acceptance checks:**
  - Counts of missing, non-positive, limit-flagged, and error-missing values reported per feature, stratified by `p_habitable`.
  - Distinction between `pl_bmasse` limit flags / minimum mass (`P. Min Mass (EU)` vs `P. Mass (EU)`) documented.
  - Uncertainty coverage (symmetric/asymmetric/missing) summarized for the 55/49/29 positives to inform Stage 2 resampling.
- **Status:** `COMPLETED`

### `S1-5` — Leakage & prior-inspection audit
- **Goal:** Audit all potential leakage vectors: label-defining / post-label features (e.g., `pl_insol`, `pl_eqt`, `pl_rade`, `pl_bmasse`, `p_hzd`/`p_esi` etc.), preprocessing fitted outside CV folds, group overlap on `hostname` (including binary/multi-star naming variations and duplicate rows), exact/near-duplicate planet records, and prior inspection/reuse of the existing held-out test split (517 rows, 5 positives) and positives. Check the existing scripts (`experiments/final_test_evaluation.py`, `experiments/active_learning.py`, `notebook/01_baseline_model.ipynb`, `notebook/02_model_calibration.ipynb`) line by line.
- **Dependencies:** `APPROVED S1-3`, `APPROVED S1-4`.
- **Inputs:** Existing scripts, notebooks, `data/processed/matched_data.csv`, `data/processed/exoplanet_model_dataset.csv`, `reports/*.md`.
- **Outputs:** Leakage checklist & audit report in `results/runs/s1_5_leakage_audit/`, updates to `CONTEXT.md`.
- **Acceptance checks:**
  - Every feature classified by relation to PHL label-defining equations (direct input, derived proxy, independent stellar/orbital context, observability metric).
  - Every existing script/notebook checked for out-of-fold fitting, `hostname` separation, duplicates, and test-set exposure.
  - Existing 517-row test split explicitly flagged as previously inspected (must not be called "untouched" in new paper).
  - Multi-star/alias hostname variants checked for hidden cross-split leakage.
- **Status:** `COMPLETED`

### `S1-6` — Baseline reproducibility audit (isolated copies)
- **Goal:** Reproduce the reported metrics from `experiments/final_test_evaluation.py`, `experiments/active_learning.py`, and the CV/calibration numbers from `notebook/01_baseline_model.ipynb` using new read-only wrapper/copy scripts under `research/repro/` that write **only** to `results/runs/s1_6_repro/`. Do not execute existing scripts in place. Compare every reproduced number against `results/final_evaluation/`, `results/active_learning/`, `notebook/calibration/`, and `reports/experimental_results.md`. Also audit `ResDA/04_tsm_analysis.R` statically (no live query) and confirm why it cannot run cleanly standalone.
- **Dependencies:** `APPROVED S1-1`, `APPROVED S1-5`.
- **Inputs:** Existing scripts/notebooks (read-only), `data/processed/matched_data.csv`, existing `results/` and `notebook/calibration/`.
- **Outputs:** `research/repro/` scripts, `results/runs/s1_6_repro/` (run metadata, metrics, diffs), entry in `docs/agent/EXPERIMENTS.md`.
- **Acceptance checks:**
  - Zero existing files under `results/`, `data/`, `notebook/` modified (verified via `git status` and SHA-256).
  - Side-by-side table of reported vs reproduced values (test AP/ROC-AUC/Brier/Top-K, CV AP/Brier, calibration, active learning mean ± SD, Wilcoxon, bootstrap CI, records acquired) with exact numerical differences and reasons for any mismatch.
  - Record of `ResDA/04_tsm_analysis.R` static bugs/non-reproducibility.
- **Status:** `COMPLETED`

### `S1-7` — Published PHL rule specification (pre-scoring)
- **Goal:** Specify the exact deterministic PHL habitability rule(s) strictly from published primary sources — PHL HWC page (`https://phl.upr.edu/hwc`) and Kopparapu et al. (2013) plus any published erratum (e.g. Kopparapu et al. 2013 erratum / 2014 update if referenced by PHL) — recording every coefficient, equation, unit, valid `T_eff` range, and source link/DOI. Explicitly define handling of (a) radius vs minimum mass criteria, (b) optimistic vs conservative HZ boundaries, (c) missing inputs, (d) eccentric orbits (e.g. flux averaging vs semi-major axis), and (e) ranking/tie-breaking rule for AP and Top-K **before** scoring on any dataset. If snapshot-era PHL criteria differ from current PHL criteria, specify both rules. Check the exploratory lead (radius ≤ 2.5 R⊕ ranked by closeness to Earth insolation) only to note its post-hoc status — it must **not** be used in the paper.
- **Dependencies:** `APPROVED S1-2`, `APPROVED S1-4`.
- **Inputs:** Primary literature & PHL docs (URLs/DOIs verified); `S1-2` findings on snapshot-era vs current criteria.
- **Outputs:** Rule specification document (`results/runs/s1_7_phl_rule_spec/phl_rule_spec.md`), reference implementation draft in `research/phl_rule.py`, and boundary-case specification for unit tests. (No scoring on dataset until approved / Stage 2.)
- **Acceptance checks:**
  - Every numerical coefficient traced to an exact published equation/table with DOI/URL (zero coefficients from memory; any unreachable source marked `UNVERIFIED` and task marked `BLOCKED` if core source is missing).
  - Pre-specified handling for missing inputs, eccentric orbits, invalid `T_eff` range, and ties.
  - Snapshot-era vs current PHL rule differences documented; both specified if different.
  - No score tuning performed against project data.
- **Status:** `COMPLETED`

### `S1-8` — Prior work & novelty assessment
- **Goal:** Search for and critically assess prior work relevant to the research question, explicitly checking at minimum:
  1. PASP active learning study (`arXiv:2602.23666`)
  2. Physics-informed UMAP–KNN preprint (`Research Square rs-9622617`)
  3. Kepler & TESS circularity audit by M. H. Habib (2026)
  4. PAGER (`SSRN 6815943`)
  5. Follow-up priority-list preprint (`arXiv:2611.31181`)
  Plus any other directly relevant PHL/ML circularity or active-learning papers found. Honestly report what was read in full vs abstract/metadata only vs inaccessible. Assess whether SpaceRes's research question has already been answered; if so, say so clearly and stop.
- **Dependencies:** `APPROVED S1-2`, `APPROVED S1-7` (can be started after `S1-1` if preferred, sequential approval still applies).
- **Inputs:** Web search / accessible scholarly pages; `S1-2` and `S1-7` scope.
- **Outputs:** `results/runs/s1_8_prior_work/prior_work_review.md` with structured table (citation, DOI/link, read depth, dataset/method, key finding, overlap with SpaceRes, gap remaining).
- **Acceptance checks:**
  - All 5 named works explicitly checked with verified DOI/URL or explicit note if not found/inaccessible.
  - Exact read depth (`FULL TEXT`, `ABSTRACT/PREVIEW`, `METADATA ONLY`, `NOT FOUND`) stated for each reference.
  - Explicit novelty verdict: `NOVEL`, `PARTIALLY ANSWERED`, or `ALREADY ANSWERED` (with rationale).
  - Zero fabricated citations or findings; any unverified detail marked `UNVERIFIED`.
- **Status:** `COMPLETED`

### `S1-9` — Methodology proposal (`docs/agent/METHODOLOGY.md`)
- **Goal:** Draft the complete, pre-registered methodology in `docs/agent/METHODOLOGY.md`, covering: primary research question and exact comparison (fixed PHL rule(s) vs ML models), primary metric, secondary analyses (active learning, ablations, borderline/missing/uncertain cases, error resampling, TSM shortlist, optional post-snapshot temporal check), dataset & matching strategy (including missing-data handling), feature sets, grouped repeated nested CV scheme (verifying positives per fold; proposing reduced folds if needed), seeds, hyperparameter grids, calibration procedure, confidence intervals & paired statistical tests respecting host-system grouping and non-independence of repeated splits/seeds plus multiple-comparison corrections, decision thresholds defining **"ML adds nothing"**, **"ML adds something"**, and **"inconclusive"**, required dependencies (e.g., `xgboost`), unit-test plan, and compute-time estimate.
- **Dependencies:** `APPROVED S1-1` through `APPROVED S1-8`.
- **Inputs:** All Stage 1 audit outputs; `CONTEXT.md`.
- **Outputs:** Draft `docs/agent/METHODOLOGY.md`, entry in `docs/agent/DECISIONS.md` listing methodological choices requiring approval.
- **Acceptance checks:**
  - Every Stage 2 bullet is explicitly specified with formulas, seeds, grids, and statistical tests.
  - Decision criteria for "ML adds nothing" / "ML adds something" / "inconclusive" are quantitative and unambiguous.
  - Compute estimate provided for smoke tests and full runs.
  - Any new dependencies (e.g. `xgboost`) flagged for approval before installation.
  - Explicit note on whether Stage 1 revealed any need to revise scope or stop.
- **Status:** `COMPLETED`

### GATE 1 → Stage 2
- **Required approval:** Explicit user reply `APPROVED STAGE 2` (granted 2026-12-24, `D-018`; `METHODOLOGY.md` frozen).
- **Effect:** `docs/agent/METHODOLOGY.md` is frozen. Any later change requires a new entry in `docs/agent/DECISIONS.md`, explicit approval, and tagging results as pre- or post-outcome change.

---

## Stage 2: Experiments

> **Stage rule:** All new code in `research/` (scripts + configs); all outputs in `results/runs/<experiment_id>/`. Run a small smoke test before each full run. Never tune, reselect features, or alter the PHL rule to make ML or active learning look better. A negative result is valid. Every run folder holds: config, seeds, Git commit, data checksums, package versions, log, per-fold predictions, and metrics, plus a one-command rerun documented in `EXPERIMENTS.md`.

### `S2-1` — Research codebase scaffold, data snapshot & core unit tests
- **Goal:** Install approved pinned dependencies (only after explicit approval). Build `research/` reusable modules (config loader, run-manifest/provenance writer, alias-based dataset builder writing to `results/runs/<id>/`, `phl_rule.py`, grouped CV utilities, metrics/bootstrap helpers) and `research/tests/` covering: (a) name/alias matching & collision rejection, (b) PHL rule boundary cases (HZ inner/outer edges, radius/mass limits, missing inputs, eccentric orbits, valid `T_eff` bounds, tie-breaking), and (c) host-system group separation (zero overlap).
- **Dependencies:** `APPROVED STAGE 2` + approval for any new dependencies / dataset snapshot downloads (if any).
- **Inputs:** Frozen `METHODOLOGY.md`, `data/raw/PHL-EC.csv`, approved NASA snapshot (existing `ResDA/NASA_exoplanet_dataset.csv` / `tsm_validated_candidates.csv`, or newly snapshotted & dated `pscomppars` if approved).
- **Outputs:** `research/` modules, `research/tests/`, `results/runs/s2_1_dataset_build/` (built dataset + provenance + checksums), pytest log.
- **Acceptance checks:**
  - All unit tests pass.
  - Zero duplicate planet records and zero `hostname` leakage verified by test.
  - Dataset build script produces reproducible CSV matching SHA-256 on rerun; matching summary reconciled with `S1-3`.
  - No existing files in `data/`, `results/`, `notebook/`, `ResDA/` altered.
- **Status:** `COMPLETED`

### `S2-2` — Primary benchmark: PHL rule(s) vs LR, Random Forest, XGBoost
- **Goal:** Run smoke test, then full host-star grouped, repeated nested CV comparing fixed published PHL rule(s) (snapshot-era and current, if different) against Logistic Regression, Random Forest, and XGBoost. Fit all preprocessing (imputation, scaling, tuning, calibration, any resampling) strictly inside training folds. Record AP, Precision@K, Recall@K, Brier, Log Loss, calibration metrics, host-system-resampled CIs, and paired tests with multiple-comparison correction.
- **Dependencies:** `APPROVED S2-1`.
- **Inputs:** `S2-1` dataset & modules, frozen `METHODOLOGY.md` configs.
- **Outputs:** `results/runs/s2_2_smoke/` and `results/runs/s2_2_primary_cv/` (configs, seeds, commit, checksums, versions, logs, per-fold predictions, metrics, statistical test table), `EXPERIMENTS.md` entries.
- **Acceptance checks:**
  - Smoke test passes before full run; both logged in `EXPERIMENTS.md`.
  - Inner/outer fold positive counts and zero `hostname` overlap logged and verified.
  - Pre-specified statistical tests and multiple-comparison corrections executed verbatim from `METHODOLOGY.md`.
  - Outcome categorized against frozen decision rule ("adds nothing" / "adds something" / "inconclusive").
- **Status:** `COMPLETED`

### `S2-3` — Feature-group ablations (incl. Earth Similarity if available)
- **Goal:** Run smoke test and full repeated nested CV evaluating the pre-specified feature-group ablations (e.g., PHL-defining inputs only, non-defining stellar/orbital context only, combined, full + TSM, and Earth Similarity columns from PHL if approved in `METHODOLOGY.md`).
- **Dependencies:** `APPROVED S2-2` (or `S2-1` if run independently, sequentially approved).
- **Inputs:** `S2-1` dataset, frozen `METHODOLOGY.md` feature-group specs.
- **Outputs:** `results/runs/s2_3_smoke/` and `results/runs/s2_3_ablations/`, `EXPERIMENTS.md` entries.
- **Acceptance checks:**
  - Exact same outer splits/seeds and preprocessing protocol as `S2-2`.
  - Paired comparisons against primary models and PHL rule with multiple-comparison correction.
- **Status:** `COMPLETED`

### `S2-4` — Active learning at equal planet budgets
- **Goal:** Run smoke test and full paired active learning simulations comparing uncertainty sampling vs random sampling vs highest-score-first vs rule-based selection at **equal budgets defined in planets revealed** (also reporting host systems revealed). Use the exact same starting pool for paired runs, report newly discovered positives separately from the starting pool, and test with appropriate paired statistics respecting shared underlying data and multiple comparisons.
- **Dependencies:** `APPROVED S2-1` (and `APPROVED S2-2` sequentially).
- **Inputs:** `S2-1` dataset, frozen `METHODOLOGY.md` active learning protocol.
- **Outputs:** `results/runs/s2_4_smoke/` and `results/runs/s2_4_active_learning/` (per-round histories, paired diffs, stats), `EXPERIMENTS.md` entries.
- **Acceptance checks:**
  - Budget equality in planets revealed verified programmatically across all strategies and runs (also logging host systems revealed).
  - Shared starting pool verified per simulation seed.
  - Newly found positives reported separately from starting-pool positives (both planet-level and system-level).
  - Test/evaluation pool isolation verified.
- **Status:** `COMPLETED`

### `S2-5` — Borderline, missing-value, and measurement-uncertainty analysis
- **Goal:** Evaluate PHL rule(s) and ML models specifically on (a) pre-defined borderline cases (boundary definition frozen in `METHODOLOGY.md` before running), (b) records with missing values (vs complete cases), and (c) uncertain measurements via Monte Carlo resampling within catalogue errors (using the pre-specified handling of asymmetric and missing errors).
- **Dependencies:** `APPROVED S2-2`.
- **Inputs:** `S2-1` dataset (with error columns), `S2-2` models/configs, frozen borderline & error-resampling specs.
- **Outputs:** `results/runs/s2_5_smoke/` and `results/runs/s2_5_robustness/` (per-subset metrics, flip/stability rates, error-resampling distributions), `EXPERIMENTS.md` entries.
- **Acceptance checks:**
  - "Borderline" definition matches frozen `METHODOLOGY.md` verbatim (zero post-hoc adjustment).
  - Asymmetric and missing errors handled strictly per `METHODOLOGY.md`; coverage counts logged.
  - Label/ranking stability quantified for both PHL rule(s) and ML models.
- **Status:** `COMPLETED`

### `S2-6` — Secondary TSM shortlist analysis
- **Goal:** Analyse TSM strictly as a separate atmospheric-observability score on candidate shortlists generated by the PHL rule(s) and ML models (e.g., overlap, rank correlation, observability distribution, and clearly labeled priority-score products such as score × TSM percentile — never described as a probability or habitability evidence).
- **Dependencies:** `APPROVED S2-2`.
- **Inputs:** `S2-1` dataset (with `calculated_tsm` and `pl_tsm`), `S2-2` out-of-fold predictions.
- **Outputs:** `results/runs/s2_6_tsm_shortlist/` (tables, data CSVs, provenance), `EXPERIMENTS.md` entries.
- **Acceptance checks:**
  - Clear separation between habitability-label ranking and spectroscopic observability.
  - No product score called a probability anywhere in tables or outputs.
  - Coverage/missingness of TSM among shortlisted planets explicitly reported.
- **Status:** `COMPLETED`

### `S2-7` — Optional temporal evaluation (post-snapshot PHL planets)
- **Goal:** If a dated, newer PHL catalogue snapshot is approved for download (or provided by the user), evaluate frozen `S2-2` models and PHL rule(s) on **planets newly added after the original snapshot**. Report changed PHL criteria or changed labels for previously existing planets **separately** from newly added planets. If no suitable snapshot is available or approved, formally record the reason and skip.
- **Dependencies:** `APPROVED S2-2` + explicit user approval to download/use newer PHL snapshot (if applicable).
- **Inputs:** Original `data/raw/PHL-EC.csv` + approved dated post-snapshot PHL CSV (if available).
- **Outputs:** `results/runs/s2_7_temporal/` (snapshot provenance, diff of added planets vs label-changed planets, metrics) OR `SKIPPED` record in `DECISIONS.md` and `EXPERIMENTS.md`.
- **Acceptance checks:**
  - Snapshot source, query/URL, download date, and SHA-256 recorded if downloaded.
  - Newly added planets strictly separated from planets whose label/criteria changed.
  - If skipped, reason clearly documented and approved.
- **Status:** `COMPLETED`

### GATE 2 → Stage 3
- **Required approval:** Explicit user reply `APPROVED STAGE 3` (granted 2026-12-31, `D-025`).
- **Effect:** Experiments are finalized. No new experimental runs without logging a post-hoc / exploratory decision in `DECISIONS.md` and receiving approval.

---

## Stage 3: Documentation & Traceability

> **Stage rule:** Write final research documentation under `docs/research/`. Every number, table, and figure is script-generated and traceable: claim → output file → script → config → commit. Separate planned from exploratory analyses. Claim nothing the outputs do not support. Do **not** draft a journal manuscript unless explicitly asked.

### `S3-1` — Script-generated tables, figures & traceability generator
- **Goal:** Build `research/reporting/` scripts that read completed `results/runs/<id>/` outputs and deterministically generate all summary tables (CSV/Markdown), figures (PNG/SVG), and a master traceability matrix mapping every claim → output file → script → config → Git commit.
- **Dependencies:** `APPROVED STAGE 3`.
- **Inputs:** All approved Stage 1 & Stage 2 run folders under `results/runs/`, `EXPERIMENTS.md`.
- **Outputs:** `research/reporting/` scripts, `results/runs/s3_1_figures_tables/`, `docs/research/TRACEABILITY.md`.
- **Acceptance checks:**
  - Zero hard-coded numbers in reporting scripts or `TRACEABILITY.md`.
  - Every table and figure is regenerated cleanly with a single documented command.
  - Every claim cites an exact output path, generating script, config file, and commit SHA.
- **Status:** `COMPLETED`

### `S3-2` — Research documentation suite (`docs/research/`)
- **Goal:** Write comprehensive, plain-language, publication-grade technical documentation in `docs/research/` covering: research process & audit findings, frozen methodology (plus any logged deviations), experiments, results, statistical analysis, limitations, novelty assessment, and conclusions. Clearly separate pre-registered (planned) analyses from exploratory/historical analyses (including `reports/`).
- **Dependencies:** `APPROVED S3-1`.
- **Inputs:** `docs/research/TRACEABILITY.md`, `results/runs/s3_1_figures_tables/`, `docs/agent/*.md`, `reports/` (historical reference only, never edited).
- **Outputs:** `docs/research/` markdown files (e.g., `01_overview.md`, `02_audit.md`, `03_methodology.md`, `04_results.md`, `05_statistics.md`, `06_limitations_and_conclusions.md`), updated `WORKFLOW.md` and `CONTEXT.md`.
- **Acceptance checks:**
  - Every numeric claim matches `TRACEABILITY.md` and underlying run CSVs exactly.
  - Planned vs exploratory vs historical findings explicitly labeled.
  - No causal or real-habitability probability claims; `p_habitable` treated strictly as a catalogue-derived proxy label; TSM treated strictly as observability.
  - `reports/` remains completely unmodified.
  - No journal manuscript drafted.
- **Status:** `COMPLETED`

### `S3-3` — Final integrity, reproducibility & Git sign-off check
- **Goal:** Run a clean verification pass: confirm all test suites pass, spot-verify rerun commands, verify no raw data or unintended files are staged, confirm every run in `EXPERIMENTS.md` (including failed/abandoned runs) is accounted for, present final `git status` / diff summary for user-approved commit.
- **Dependencies:** `APPROVED S3-2`.
- **Inputs:** Full repository state, `docs/agent/*.md`, `docs/research/*.md`, `results/runs/`.
- **Outputs:** Final verification report in chat and `docs/agent/WORKFLOW.md` handoff.
- **Acceptance checks:**
  - Clean check of `git status` (no `data/raw/`, no overwritten legacy files, no edits to `reports/`).
  - All links/paths in `docs/` valid.
  - Open `TODO` / `UNVERIFIED` items explicitly listed.
  - Commit performed **only** after explicit user approval, staging files by name.
- **Status:** `COMPLETED`
