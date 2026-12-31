# Proposed Name-and-Alias Matching Specification (for Stage 2 `S2-1`)

## Goals
- Eliminate the undocumented composite float-value join (`hostname` + 12 features) and **always preserve `pl_name` and `phl_name`**.
- Recover valid PHL planets whose canonical names differ from NASA `pscomppars` `pl_name` (punctuation, spaces, catalogue prefixes, `GJ`/`Gliese`, `Kepler`/`KOI`, `HD`/`HIP`).
- Prevent silent false matches, many-to-one collisions, and unlogged drops.

## Matching Hierarchy (strictly ordered; stop at first unambiguous 1:1 hit)
1. **Tier 1 — Exact canonical name:** `PHL['P. Name'] == NASA['pl_name']`.
2. **Tier 2 — Normalized name:** strip case, whitespace, hyphens, underscores, apostrophes (`re.sub(r'[\s\-_']+', '', s.lower())`).
3. **Tier 3 — Catalogue alias columns:** match normalized `PHL['P. Name Kepler']` and `PHL['P. Name KOI']` against normalized `NASA['pl_name']` (and NASA alias table if approved).
4. **Tier 4 — Curated, human-approved alias table:** `research/config/planet_aliases.csv` with columns `phl_name, nasa_pl_name, evidence_source, verified_by` (e.g., `GJ` ↔ `Gliese`, `Proxima Cen` ↔ `Proxima Centauri`, `Kapteyn` ↔ `Kapteyn's` — **every entry explicitly cited and human-verified**).

## Mandatory Safeguards & Validation
1. **1:1 uniqueness:** Reject any normalized/alias key mapping to >1 row on either side (`validate='one_to_one'`). Log collisions and fail fast.
2. **Physical sanity cross-check:** For every matched pair (all tiers), compute `period_rel_diff` and `rade_ratio`; flag pairs with `period_rel_diff > 0.05` or `rade_ratio` outside `[0.5, 2.0]` for manual review (never silently drop or accept).
3. **Host-star consistency:** Check normalized host name match (allow curated host alias mapping, e.g., `GJ` ↔ `Gliese`).
4. **Audit log output:** Every run writes `match_audit.csv` recording `phl_name, nasa_pl_name, match_tier, period_rel_diff, rade_ratio, host_match` plus `unmatched_phl.csv`.
5. **Separate TSM attachment:** Attach `calculated_tsm` / `pl_tsm` with a **LEFT JOIN on `pl_name`** so non-transiting or TSM-missing planets are **never dropped** from the habitability-label benchmark!

## Unit Tests Required (`research/tests/test_matching.py`)
- Exact, case/hyphen/space normalization, Kepler/KOI alias, and curated alias tier precedence.
- Duplicate key / collision rejection on both left and right sides.
- Physical mismatch flagging (period > 5% diff, radius ratio outside [0.5, 2.0]).
- Preservation of `pl_name`, `hostname`, and `p_habitable` with zero row loss on TSM left join.
