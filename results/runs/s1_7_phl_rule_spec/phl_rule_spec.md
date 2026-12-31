# S1-7: Published Deterministic PHL Habitability Rule Specification (Pre-Scoring)

> **Status:** Pre-scoring specification (`S1-7`). **Not yet scored on any dataset.**
> **Primary sources:**
> - PHL Habitable Worlds Catalog (HWC): <https://phl.upr.edu/hwc>
> - Kopparapu et al. (2013), *ApJ* 765, 131 — DOI: `10.1088/0004-637X/765/2/131`
> - Kopparapu et al. (2013) **Erratum**, *ApJ* 770, 82 — DOI: `10.1088/0004-637X/770/1/82`
> - Kopparapu et al. (2014), *ApJL* 787, L29 — DOI: `10.1088/2041-8205/787/2/L29`

---

## 1. Habitable Zone Flux Boundaries (Kopparapu et al. 2013 + Erratum)

Effective stellar flux boundary $S_{\text{eff}}$ (in Earth solar-constant units, $S_\oplus$) as a function of stellar effective temperature $T_{\text{eff}}$ (K), with $T_* = T_{\text{eff}} - 5780\text{ K}$:

$$S_{\text{eff}}(T_{\text{eff}}) = S_{\text{eff},\odot} + a\,T_* + b\,T_*^2 + c\,T_*^3 + d\,T_*^4$$

Valid stellar temperature domain in Kopparapu et al. (2013, 2014): **$2600\text{ K} \le T_{\text{eff}} \le 7200\text{ K}$**.

### Table 1: Kopparapu et al. (2013) Erratum (*ApJ* 770, 82) Coefficients (Primary)

| Boundary | Sample | $S_{\text{eff},\odot}$ | $a$ | $b$ | $c$ | $d$ |
|---|---|---:|---:|---:|---:|---:|
| **Recent Venus** | Optimistic Inner | `1.7763` | `1.4336e-4` | `3.3954e-8` | `-7.6364e-12` | `-1.1950e-15` |
| **Runaway Greenhouse** | Conservative Inner | `1.0385` | `1.2456e-4` | `1.4612e-8` | `-7.6345e-12` | `-1.7511e-15` |
| **Moist Greenhouse** | Alt. Inner | `1.0140` | `8.1774e-5` | `1.7063e-8` | `-4.3241e-12` | `-6.6462e-16` |
| **Maximum Greenhouse** | Conservative Outer | `0.3507` | `5.9578e-5` | `1.6707e-9` | `-3.0058e-12` | `-5.1925e-16` |
| **Early Mars** | Optimistic Outer | `0.3207` | `5.5496e-5` | `1.2828e-9` | `-2.8558e-12` | `-4.7359e-16` |

*(Note: Verification against `PHL-EC.csv` `S. Hab Zone Min/Max (AU)` confirmed 0.1% median agreement with the 2013 Erratum Recent Venus / Early Mars boundaries. Kopparapu et al. 2014 ApJL 787, L29 1 $M_\oplus$ optimistic coefficients — Recent Venus: `S_eff_sun=1.7753, a=1.4316e-4, b=2.9875e-9, c=-7.5702e-12, d=-1.1635e-15`; Early Mars: `S_eff_sun=0.3179, a=5.4513e-5, b=1.5313e-9, c=-2.7786e-12, d=-4.8997e-16` — differ by <0.3% and are recorded for sensitivity reference.)*

A planet with incident stellar flux $S_p$ (in $S_\oplus$) lies in the Optimistic HZ iff:

$$S_{\text{Early Mars}}(T_{\text{eff}}) \le S_p \le S_{\text{Recent Venus}}(T_{\text{eff}})$$

*(Equivalently, in orbital distance: $d_{\text{Recent Venus}} \le d \le d_{\text{Early Mars}}$ where $d = \sqrt{(L/L_\odot) / S_{\text{eff}}}$.)*

---

## 2. Two Published Rule Variants (Report Both in Stage 2)

Because `S1-2` established that the 2018 `PHL-EC.csv` snapshot labels differ in two respects from current HWC criteria (`https://phl.upr.edu/hwc`), Stage 2 will report **both** pre-specified deterministic rules:

1. **Rule A — Current PHL HWC Optimistic Rule (Primary Published Standard):**
   - **Size/Mass:** `pl_rade <= 2.5` $R_\oplus$ **OR** `pl_bmasse <= 10.0` $M_\oplus$ (using `pl_bmasse`, which includes `M sin i` when true mass is unavailable).
   - **HZ:** Optimistic HZ (Recent Venus to Early Mars, Kopparapu 2013 Erratum).
   - **$T_{\text{eff}}$ domain:** Strict $[2600, 7200]\text{ K}$ (planets outside this range fail HZ check and are flagged `out_of_teff_domain`).
   - *(Secondary Conservative HWC check: `pl_rade <= 1.6` OR `pl_bmasse <= 3.0` within Runaway Greenhouse to Maximum Greenhouse.)*

2. **Rule B — Snapshot-Era PHL-EC Rule (Matches 2018 `PHL-EC.csv` Conventions):**
   - **Size:** `pl_rade <= 2.5` $R_\oplus$ (no $10\,M_\oplus$ rejection when $R \le 2.5\,R_\oplus$, matching the 13 snapshot positives with $M > 10\,M_\oplus$).
   - **HZ:** Optimistic HZ (Recent Venus to Early Mars, Kopparapu 2013 Erratum).
   - **$T_{\text{eff}}$ domain:** Clamped to $[2600, 7200]\text{ K}$ for $S_{\text{eff}}$ evaluation (matching PHL-EC's inclusion of `TRAPPIST-1` at $2550\text{ K}$ and `KIC-5522786 b` at $8719\text{ K}$).

*(Reminder: The post-hoc exploratory rule `pl_rade <= 2.5` ranked by closeness to Earth insolation from prior notes is **excluded** from the paper.)*

---

## 3. Pre-Specified Edge-Case & Ranking Rules

1. **Incident flux ($S_p$) & missing inputs:**
   - Primary flux: use NASA `pl_insol` directly when non-null and $> 0$.
   - Fallback when `pl_insol` is missing or $\le 0$: if `st_lum` ($\log_{10}(L/L_\odot)$) and `pl_orbsmax` ($> 0$) are present, compute $S_p = 10^{\text{st\_lum}} / (a^2 \sqrt{1 - e^2})$ using `pl_orbeccen` (or $e = 0$ if missing).
   - If $T_{\text{eff}}$ is missing, $S_p$ cannot be obtained, or required size/mass inputs are missing (`pl_rade` and `pl_bmasse` both missing for Rule A; `pl_rade` missing for Rule B): mark `missing_rule_input = True`, `rule_pass = 0`, and rank at the bottom (never drop rows, keeping sample size $N$ identical to ML).
2. **Eccentric orbits:**
   - Primary evaluation uses `pl_insol` (consistent with NASA `pscomppars` input feature).
   - Sensitivity evaluation uses eccentricity-adjusted mean orbital flux $\langle S_p \rangle = S_p / \sqrt{1 - e^2}$ for $0 \le e < 1$.
3. **Continuous Ranking & Tie-Breaking (for AP, ROC-AUC, Precision@K, Recall@K):**
   - **Tier 1:** `rule_pass == 1` always ranks above `rule_pass == 0`; `missing_rule_input == True` always ranks below all evaluable planets.
   - **Within-tier ranking (zero-parameter HZ-centeredness):** Rank by closeness to the logarithmic flux midpoint of the Optimistic HZ:
     $$\Delta_{\text{HZ}} = \left|\log_{10}(S_p) - \frac{1}{2}\left(\log_{10}(S_{\text{Recent Venus}}) + \log_{10}(S_{\text{Early Mars}})\right)\right|$$
     Converted to a monotonic score in $(0, 1]$ for `rule_pass == 1` (e.g., `score = 0.5 + 0.5 / (1 + Delta_HZ)`) and $[0, 0.5)$ for `rule_pass == 0` (`score = 0.5 / (1 + Delta_HZ)` for evaluable non-passers, `0.0` for `missing_rule_input`).
   - **Exact tie-breaker:** Deterministic ascending lexicographical sort on `pl_name` (or row index if `pl_name` unavailable).

---

## 4. Boundary-Case Unit Test Plan (`research/tests/test_phl_rule.py` in `S2-1`)

- Exact inner/outer HZ edge fluxes ($S_p = S_{\text{Recent Venus}}$ pass, $S_{\text{Recent Venus}} + 10^{-6}$ fail; $S_p = S_{\text{Early Mars}}$ pass, $S_{\text{Early Mars}} - 10^{-6}$ fail).
- Size/mass boundaries: $R = 2.5$ pass vs $2.501$ fail (Rule B); $R = 2.6, M = 10.0$ pass in Rule A vs fail in Rule B; $R = 2.0, M = 15.0$ pass in both.
- $T_{\text{eff}}$ boundaries: $2550\text{ K}$ and $7300\text{ K}$ fail in Rule A (`out_of_teff_domain=True`) vs evaluated with clamped $T_{\text{eff}}$ in Rule B.
- Missing inputs (`pl_insol` fallback to `st_lum`/`pl_orbsmax`, missing `st_teff` -> `score = 0.0`, `missing_rule_input = True`).
- Eccentricity adjustment ($e = 0.5 \implies \langle S_p \rangle = S_p / \sqrt{0.75}$).
- Ranking monotonicity (`rule_pass=1` > `rule_pass=0` > `missing_rule_input`) and deterministic tie-breaking.
