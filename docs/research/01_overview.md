# 1. Research Overview & Novelty

> **Primary Research Question:** *Do machine learning and active learning on PHL habitability labels (`p_habitable`) add anything beyond PHL's published criteria?*
> **Traceability:** All claims and numbers link to [TRACEABILITY.md](TRACEABILITY.md).

## 1.1 Scientific Scope & Label Definitions

- **Target (`p_habitable`):** A binary catalogue-derived proxy label from the Planetary Habitability Laboratory (PHL) Exoplanet Catalog / Habitable Worlds Catalog (`https://phl.upr.edu/hwc`). No model score or calibrated probability represents the physical probability that a planet is habitable or hosts life.
- **Role of TSM:** The Transmission Spectroscopy Metric (TSM; Kempton et al., 2018) estimates atmospheric-characterization signal-to-noise for transiting exoplanets. It is **not** evidence of habitability. Any combined ranking such as `score × TSM_percentile` is strictly an **observability priority score**, never a probability.
- **Historical vs. Pre-Registered Scope:** Earlier repository reports (`reports/`, kept unmodified as a historical record) asked whether environmental features improve on TSM alone. This audit-and-benchmark suite replaces that framing with the primary question above, evaluating **planned (pre-registered)** analyses under a frozen protocol ([METHODOLOGY.md](../agent/METHODOLOGY.md)) and separating them from historical/exploratory leads.

## 1.2 Prior Work & Novelty Context (`S1-8`)

A literature check ([prior_work_review.md](../../results/runs/s1_8_prior_work/prior_work_review.md)) inspected four located works at abstract/preview depth (one named study — M. H. Habib 2026 — was not found via public web search and remains `UNVERIFIED`):

- **El-Kholy & Hayman** ([arXiv:2602.23666](https://arxiv.org/abs/2602.23666)): Pool-based active learning (margin/uncertainty + GBDTs) on HWC+NASA reduces labeling effort vs. random/supervised baselines.
- **Worku** (`10.21203/rs.3.rs-9622617/v1` and `PAGER`): Physics-informed UMAP–KNN with Physics Violation Rate (PVR) and physics-audited surrogate ranking.
- **Viridis** ([arXiv:2611.31181](https://arxiv.org/abs/2611.31181)): Monte Carlo (`UHI v6.1`) facility-specific target prioritization incorporating catalogue uncertainties and JWST/ELT observability.

**Remaining gap addressed here:** None of those studies directly benchmark standard ML models (LR, RF, XGBoost) and active learning at **equal planet-level budgets** against PHL's own published deterministic rules under host-star-grouped repeated nested CV, error resampling, and prospective temporal evaluation.
