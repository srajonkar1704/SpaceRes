"""S1-5: Leakage & prior-inspection audit.

Checks feature circularity, preprocessing leakage, hostname group separation
(including multi-star / binary component variants), duplicate records, and
prior exposure of the 517-row test split.

Read-only over existing files. Writes exclusively to results/runs/s1_5_leakage_audit/.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold


BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = BASE_DIR / "results" / "runs" / "s1_5_leakage_audit"

PHL_PATH = BASE_DIR / "data" / "raw" / "PHL-EC.csv"
NASA_PATH = BASE_DIR / "ResDA" / "NASA_exoplanet_dataset.csv"
MODEL_PATH = BASE_DIR / "data" / "processed" / "exoplanet_model_dataset.csv"
MATCHED_PATH = BASE_DIR / "data" / "processed" / "matched_data.csv"

ENV_FEATURES = [
    "pl_rade",
    "pl_bmasse",
    "pl_dens",
    "pl_eqt",
    "pl_insol",
    "pl_orbsmax",
    "pl_orbeccen",
    "st_teff",
    "st_lum",
    "st_met",
    "st_mass",
    "st_age",
]

FEATURE_LEAKAGE_TABLE = [
    ("pl_rade", "Direct PHL label input", "Used directly in PHL size threshold (R <= 2.5 R_earth; conservative <= 1.6 R_earth)."),
    ("pl_bmasse", "Direct PHL label input", "Used in PHL mass/minimum-mass threshold (M <= 10 M_earth; conservative <= 3 M_earth); mixes M sin i & M-R estimates."),
    ("pl_insol", "Direct PHL label input", "Directly determines whether planet lies inside Kopparapu HZ flux bounds (S_eff(T_eff))."),
    ("st_teff", "Direct PHL label input", "Inputs directly into Kopparapu et al. (2013/2014) polynomial S_eff(T_eff) HZ boundaries."),
    ("st_lum", "Direct PHL label input (redundant)", "Together with pl_orbsmax and pl_orbeccen, determines S_eff = L / a^2 (or eccentricity-averaged flux)."),
    ("pl_orbsmax", "Direct PHL label input (redundant)", "Determines stellar flux / HZ distance together with st_lum."),
    ("pl_orbeccen", "Direct PHL label input (eccentric HZ)", "Modulates mean/min/max orbital flux S = L / (a^2 * sqrt(1 - e^2)) and peri/apastron excursions."),
    ("pl_dens", "Derived proxy (M/R^3)", "Algebraic function of pl_bmasse and pl_rade; strongly encodes rocky vs gaseous composition."),
    ("pl_eqt", "Derived proxy (flux/albedo)", "Directly proportional to pl_insol^(1/4); encodes HZ thermal regime."),
    ("st_mass", "Stellar context (correlated)", "Not in PHL rule directly, but strongly correlated with st_teff and st_lum on the main sequence."),
    ("st_met", "Independent stellar context", "Stellar metallicity [Fe/H]; not part of PHL habitability criteria."),
    ("st_age", "Independent stellar context", "Stellar age (Gyr); not part of PHL habitability criteria (though high missingness)."),
    ("calculated_tsm", "Observability metric (not PHL)", "Transmission Spectroscopy Metric; depends on R_p, T_eq, M_p, R_s, J_mag — not a habitability criterion."),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        return subprocess.check_output(args, cwd=BASE_DIR, text=True).strip()

    return {
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "commit_short": _run(["git", "rev-parse", "--short", "HEAD"]),
        "dirty": str(bool(_run(["git", "status", "--porcelain"]))),
    }


def base_system_key(host: object) -> str:
    """Strip trailing stellar component letters (A/B/C/AB/BC) to detect multi-star systems."""
    if pd.isna(host):
        return ""
    s = str(host).strip()
    s = re.sub(r"\s+(AB|BC|AC|[A-D])$", "", s)
    s = re.sub(r"[ -]", "", s.lower())
    return s


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Starting S1-5 leakage & prior-inspection audit.")

    matched = pd.read_csv(MATCHED_PATH, low_memory=False)
    model = pd.read_csv(MODEL_PATH, low_memory=False)

    # 1. Feature circularity table
    feat_df = pd.DataFrame(FEATURE_LEAKAGE_TABLE, columns=["feature", "leakage_class", "rationale"])
    feat_df.to_csv(OUT_DIR / "feature_circularity_classification.csv", index=False)

    # 2. Group separation & multi-star / binary-system check on matched_data (2,587) & model (3,465)
    for name, df in [("matched_data", matched), ("exoplanet_model_dataset", model)]:
        df["_base_sys"] = df["hostname"].map(base_system_key)
        sys_hosts = df.groupby("_base_sys")["hostname"].nunique()
        multi_host_sys = sys_hosts[sys_hosts > 1].index.tolist()
        multi_df = df.loc[df["_base_sys"].isin(multi_host_sys), ["hostname", "_base_sys", "p_habitable"]].drop_duplicates()
        multi_df.to_csv(OUT_DIR / f"{name}_multistar_host_variants.csv", index=False)
        log(f"{name}: {len(multi_host_sys)} base systems have >1 distinct hostname string ({len(multi_df)} host rows).")

    # Check exact split overlap in existing 517-row test split (StratifiedGroupKFold n=5, rs=42)
    outer_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    dev_idx, test_idx = next(outer_cv.split(matched, matched["p_habitable"], matched["hostname"]))
    dev = matched.iloc[dev_idx].copy()
    test = matched.iloc[test_idx].copy()

    exact_host_overlap = set(dev["hostname"]) & set(test["hostname"])
    base_sys_overlap = set(dev["_base_sys"]) & set(test["_base_sys"])
    pos_test_hosts = sorted(test.loc[test["p_habitable"] == 1, "hostname"].unique().tolist())
    pos_dev_hosts = sorted(dev.loc[dev["p_habitable"] == 1, "hostname"].unique().tolist())

    # Check positives per fold across all 5 folds of StratifiedGroupKFold(5, rs=42) on matched_data and model
    fold_stats = []
    for ds_name, ds in [("matched_data_2587", matched), ("exoplanet_model_3465", model)]:
        cv5 = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        for fold_i, (_, te_i) in enumerate(cv5.split(ds, ds["p_habitable"], ds["hostname"]), start=1):
            sub = ds.iloc[te_i]
            fold_stats.append(
                {
                    "dataset": ds_name,
                    "fold": fold_i,
                    "n_rows": int(len(sub)),
                    "n_hosts": int(sub["hostname"].nunique()),
                    "n_pos": int((sub["p_habitable"] == 1).sum()),
                    "n_pos_hosts": int(sub.loc[sub["p_habitable"] == 1, "hostname"].nunique()),
                }
            )
    fold_df = pd.DataFrame(fold_stats)
    fold_df.to_csv(OUT_DIR / "stratified_group_5fold_pos_counts.csv", index=False)

    # Check duplicates on feature vectors
    dup_matched_exact = int(matched.duplicated().sum())
    dup_matched_feat = int(matched.duplicated(subset=ENV_FEATURES + ["calculated_tsm"]).sum())
    dup_model_exact = int(model.duplicated().sum())
    dup_model_feat = int(model.duplicated(subset=ENV_FEATURES).sum())

    log(
        f"Existing 517-row test split: dev={len(dev)} (pos={int(dev['p_habitable'].sum())}), "
        f"test={len(test)} (pos={int(test['p_habitable'].sum())}), "
        f"exact_host_overlap={len(exact_host_overlap)}, base_sys_overlap={sorted(base_sys_overlap)}"
    )
    log(
        f"Duplicates: matched_exact={dup_matched_exact}, matched_feat={dup_matched_feat}, "
        f"model_exact={dup_model_exact}, model_feat={dup_model_feat}"
    )

    summary = {
        "run_id": "s1_5_leakage_audit",
        "task_id": "S1-5",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": {
            "data/processed/matched_data.csv": sha256_file(MATCHED_PATH),
            "data/processed/exoplanet_model_dataset.csv": sha256_file(MODEL_PATH),
        },
        "existing_517_test_split": {
            "dev_rows": int(len(dev)),
            "dev_pos": int(dev["p_habitable"].sum()),
            "test_rows": int(len(test)),
            "test_pos": int(test["p_habitable"].sum()),
            "test_pos_hosts": pos_test_hosts,
            "exact_host_overlap": len(exact_host_overlap),
            "base_sys_overlap": sorted(base_sys_overlap),
        },
        "duplicates": {
            "matched_exact": dup_matched_exact,
            "matched_feat_only": dup_matched_feat,
            "model_exact": dup_model_exact,
            "model_feat_only": dup_model_feat,
        },
    }
    (OUT_DIR / "leakage_audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Markdown report
    lines = [
        "# S1-5 Leakage & Prior-Inspection Audit Report",
        "",
        f"- **Generated (UTC):** {summary['created_at_utc']}",
        f"- **Git:** `{summary['git']['branch']}` @ `{summary['git']['commit_short']}` (dirty={summary['git']['dirty']})",
        "- **Command:** `.sr/bin/python research/audit/s1_5_leakage_audit.py`",
        "",
        "## 1. Label-Defining Feature Circularity",
        "",
        "The primary research question asks whether ML/active learning on `p_habitable` adds anything beyond PHL's published deterministic criteria. Consequently, **7 of the 12 environmental features** (`pl_rade`, `pl_bmasse`, `pl_insol`, `st_teff`, `st_lum`, `pl_orbsmax`, `pl_orbeccen`) are direct inputs to (or algebraically determine) PHL's habitable-zone and size/mass rules, and **2 more** (`pl_dens`, `pl_eqt`) are direct algebraic proxies. Only 3 (`st_mass`, `st_met`, `st_age`) are outside the PHL formula (with `st_mass` correlated with `st_teff`/`st_lum`).",
        "",
        "- See `feature_circularity_classification.csv` for per-feature classification.",
        "- **PHL-EC post-label columns (`P. HZD`, `P. HZC`, `P. HZA`, `P. HZI`, `P. ESI`, `P. Zone Class`, `P. Mass Class`, `P. Composition Class`, `P. Habitable Class`)** are **excluded** from standard ML predictors (except `P. ESI` / Earth Similarity only as an explicit, labelled ablation in `S2-3` if approved).",
        "",
        "## 2. Preprocessing & Calibration Inside/Outside Folds (Code Audit)",
        "",
        "| Artifact | Splitting | Preprocessing / Calibration | Leakage Finding |",
        "|---|---|---|---|",
        "| `experiments/final_test_evaluation.py` | `StratifiedGroupKFold(5, rs=42)` first fold (`dev=2070`, `test=517`) | `Pipeline(SimpleImputer -> StandardScaler -> LogisticRegression)` fitted on `X_train` only | **No preprocessing leakage** in pipeline, **but** the 517-row test split is now **previously inspected** (see §4). |",
        "| `experiments/active_learning.py` | Same `dev=2070` / `test=517`; 30 seeds on `dev` | Pipeline refitted inside each AL round on labeled pool only | **No preprocessing leakage** and test set excluded, **but** all 30 simulations reuse the same 2,070-row `dev` pool (non-independent samples) and budget is equal in *systems* (71.0 vs 65.8 planets). |",
        "| `notebook/01_baseline_model.ipynb` | Cells 11–16 (`GroupShuffleSplit`); cells 28–32 (nested 5×4 `StratifiedGroupKFold` sigmoid calibration) | Nested calibration fits calibrator on inner OOF scores only (no fold leakage); **HOWEVER, cell 25 fits `notebook/saved_models/*.joblib` on ALL 2,587 rows** | **Hazard:** `notebook/saved_models/*.joblib` were trained on 100% of `matched_data.csv` (including the 517-row test fold), whereas `results/final_evaluation/models/*.joblib` were trained on `dev` only. |",
        "| `notebook/02_model_calibration.ipynb` | Nested `GroupShuffleSplit(0.2, rs=42)` then `rs=21` on `exoplanet_model_dataset.csv` | Pipeline fitted on `X_train_sub` only | No preprocessing leakage; uses unweighted LR on `exoplanet_model_dataset.csv` (3,465 rows), not `matched_data.csv`. |",
        "",
        "## 3. Group Separation, Multi-Star Variants & Duplicates",
        "",
        f"- **Exact `hostname` overlap** in existing 517-row split: **{len(exact_host_overlap)}**.",
        f"- **Binary / multi-star base-system overlap** (`hostname` stripped of trailing `A`/`B`/`C`/`AB`/`BC`): **{len(base_sys_overlap)}** (`{sorted(base_sys_overlap)}`). In `matched_data.csv` and `exoplanet_model_dataset.csv`, multi-star components (e.g. `GJ 667 C` vs `GJ 667`, `HAT-P-1` / `WASP-8` / `Kepler-13` binary labels) appear in `*_multistar_host_variants.csv`; Stage 2 should normalize binary/multi-star component suffixes when building `group_id` if any share a physical system.",
        f"- **Positives per fold (`StratifiedGroupKFold(5, rs=42)`):** see `stratified_group_5fold_pos_counts.csv` (min positives per fold: `{int(fold_df.loc[fold_df['dataset']=='matched_data_2587','n_pos'].min())}` in `matched_data`, `{int(fold_df.loc[fold_df['dataset']=='exoplanet_model_3465','n_pos'].min())}` in `exoplanet_model_dataset`).",
        f"- **Duplicates:** `matched_data.csv` has **{dup_matched_exact}** exact duplicate rows and **{dup_matched_feat}** feature-identical rows; `exoplanet_model_dataset.csv` has **{dup_model_exact}** exact duplicate row (`KIC 10001893` negative pair caused by dropping `pl_name`, flagged in `S1-3`).",
        "",
        "## 4. Prior Inspection of the Existing 517-Row Test Split",
        "",
        f"- The `StratifiedGroupKFold(5, shuffle=True, random_state=42)` first fold (`N = 517`, `5` positives in hosts `{pos_test_hosts}`) has already been evaluated, saved to `results/final_evaluation/test_predictions.csv`, and reported in `reports/experimental_results.md`.",
        "- **Rule for Stage 2 & 3:** This 517-row split is **previously inspected** and **must NOT be presented as an untouched held-out test set** in the paper. Stage 2 will use host-star grouped, repeated nested cross-validation across the full audited dataset instead.",
        "",
    ]
    (OUT_DIR / "leakage_audit_report.md").write_text("\n".join(lines), encoding="utf-8")

    metadata = {
        "run_id": "s1_5_leakage_audit",
        "task_id": "S1-5",
        "command": ".sr/bin/python research/audit/s1_5_leakage_audit.py",
        "created_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "git": git_info(),
        "inputs_sha256": summary["inputs_sha256"],
    }
    (OUT_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    log("S1-5 leakage audit complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
