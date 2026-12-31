# S1-8: Prior Work & Novelty Assessment

> **Research Question:** *Do machine learning and active learning on PHL habitability labels add anything beyond PHL's published criteria?*
> **Date:** 2026-12-24
> **Method:** Web search & public metadata/abstract inspection (`search_web`; no datasets downloaded, no paywalled full texts accessed).

---

## 1. Summary Table of Checked Works

| # | Work | Verified Link / DOI | Read Depth | Dataset / Method | Key Finding | Overlap & Remaining Gap vs. SpaceRes |
|---|---|---|---|---|---|---|
| 1 | **El-Kholy & Hayman** — *Active Learning for Planet Habitability Classification under Extreme Class Imbalance* (PASP) | [arXiv:2602.23666](https://arxiv.org/abs/2602.23666) | `ABSTRACT/PREVIEW` | Consolidated HWC + NASA Exoplanet Archive (~1% pos); pool-based active learning (margin/uncertainty sampling) with gradient-boosted decision trees | Active learning substantially reduces labeling effort vs. random/supervised baselines under extreme imbalance | **High overlap** on active learning for PHL/HWC labels. **Gap:** Does not test whether ML + active learning add value *beyond PHL's published deterministic rules* at **equal planet-level budgets**, with host-star grouping and newly discovered positives separated from the starting pool (from abstract/summary). |
| 2 | **Samuel Worku** — *Physics-Informed UMAP–KNN Framework for Interpretable and Physically Consistent Exoplanet Habitability Screening* | DOI: `10.21203/rs.3.rs-9622617/v1` (Research Square) | `ABSTRACT/PREVIEW` | PHL/HWC data; UMAP dimensionality reduction + KNN classifier + Physics Violation Rate (PVR) | Enforces and quantifies physical consistency with HZ constraints, mitigating black-box ML limitations | **Moderate overlap** on PHL physical-consistency auditing. **Gap:** Proposes an interpretable UMAP–KNN surrogate rather than benchmarking LR/RF/XGBoost and active learning directly against published deterministic PHL rules under host-grouped repeated nested CV. |
| 3 | **M. H. Habib (2026)** — *Kepler and TESS circularity audit* | `NOT FOUND / UNVERIFIED` | `NOT FOUND` | `UNVERIFIED` (web search returned no verified paper matching M. H. Habib 2026 circularity audit) | `UNVERIFIED` | **Caveat:** Could not locate or verify this study via public search; if the user provides a URL/PDF, it should be checked before Stage 3 citation. |
| 4 | **Samuel Worku** — *PAGER: A Physics-Audited Exoplanet Follow-up Prioritisation Framework* (`SSRN 6815943` unverified directly) | SSRN ID `6815943` (`UNVERIFIED` via search index; framework summary via ResearchGate/GitHub) | `ABSTRACT/PREVIEW` | Physics-audited surrogate ranking & geometric/HZ constraints on Kepler/TESS/PHL candidates | Integrates astrophysical/geometric constraints to filter and prioritize candidates for follow-up | **Moderate overlap** on physics-audited prioritization. **Gap:** Exact metrics and whether it compares directly against deterministic PHL rules + equal-planet-budget AL are `UNVERIFIED` without full text. |
| 5 | **Effy Viridis** — *Probabilistic, facility-specific prioritisation of temperate exoplanets for atmospheric characterisation with JWST and the ELT* | [arXiv:2611.31181](https://arxiv.org/abs/2611.31181) | `ABSTRACT/PREVIEW` | 6,112 NASA Exoplanet Archive planets; `UHI v6.1` Monte Carlo (10,000 draws) with climate, XUV retention, composition classes, and JWST/ELT observability | Propagates catalogue errors & facility observability to produce probabilistic target lists (255 rocky, 71 Hycean at 5σ) | **Complementary.** Shares error propagation and decoupling of habitability vs. observability (TSM), **but** builds a forward physical/facility Monte Carlo index rather than auditing ML/active learning on PHL labels against PHL's own rules. |

---

## 2. Honest Assessment of Novelty & Stop/Go Recommendation

- **Verdict:** **`PARTIALLY ANSWERED / NOVELTY REMAINS` (Go to `S1-9`)**
- **What is already established in recent preprints:**
  - Active learning on HWC/NASA labels reduces query counts vs. random sampling (`arXiv:2602.23666`).
  - Black-box ML on PHL labels requires physics-consistency auditing (`rs-9622617`, `PAGER`).
  - Catalogue error propagation and facility-specific observability (rather than raw ML scores) are essential for follow-up target lists (`arXiv:2611.31181`).
- **What remains unanswered (SpaceRes's specific contribution):**
  1. **Direct rule vs. ML benchmark:** Testing whether LR, RF, and XGBoost add *any* ranking, calibration, or Top-K value beyond the published deterministic PHL rules (`hwc_optimistic` and `phl_ec_snapshot`) on the exact same dataset, using host-star grouped repeated nested CV.
  2. **De-biased active learning at equal planet budgets:** Evaluating uncertainty vs. random vs. highest-score-first vs. **rule-based selection** when budgets are equalized in **planets revealed** (not host systems) and newly discovered positives are separated from the starting pool.
  3. **Robustness under missingness, borderline cases, and catalogue error resampling** (`S2-5`), plus **strictly separating TSM** as an observability shortlist score (`S2-6`).
- **Honest limitations of this review:** Full PDFs of the 4 located preprints were not read (abstract/summary depth only), and M. H. Habib (2026) and the direct SSRN landing page for `6815943` could not be verified via web search.
