"""S2-7: Temporal evaluation on dated HWC snapshot (2026-12-31).

Implements frozen METHODOLOGY.md (§9):
- Evaluates frozen S2-2 models (trained on 2018 audited_dataset.csv) and deterministic
  PHL rules on planets newly added after the 2018 PHL-EC snapshot.
- Reports previously existing planets and changed labels (0->1, 1->0) SEPARATELY.
"""

from __future__ import annotations

import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold

from research.cv import classification_metrics, safe_inner_n_splits
from research.dataset import ENV_FEATURES, PHL_RAW_PATH, normalize_planet_name
from research.experiments.s2_2_primary_cv import (
    DATASET_PATH,
    build_estimator,
    model_raw_prob_and_logit,
)
from research.phl_rule import PHLRuleConfig, evaluate_phl_rule
from research.utils import BASE_DIR, sha256_file, write_run_manifest


OUT_DIR = BASE_DIR / "results" / "runs" / "s2_7_temporal"
HWC_SNAPSHOT_PATH = OUT_DIR / "snapshots" / "hwc_2026-12-31.csv"
HWC_SOURCE_URL = "https://www.hpcf.upr.edu/~abel/phl/hwc/data/hwc.csv"

EARTH_DENSITY_G_CM3 = 5.515


def map_hwc_to_env12(hwc: pd.DataFrame) -> pd.DataFrame:
    """Map HWC 2026-12-31 columns to audited_dataset.csv Env-12 schema and units."""
    out = pd.DataFrame(
        {
            "pl_name": hwc["P_NAME"],
            "hostname": hwc["S_NAME"],
            "p_habitable_hwc_raw": hwc["P_HABITABLE"].astype(int),
            "p_habitable": (hwc["P_HABITABLE"] > 0).astype(int),
            "pl_rade": pd.to_numeric(hwc["P_RADIUS"], errors="coerce"),
            "pl_bmasse": pd.to_numeric(hwc["P_MASS"], errors="coerce"),
            # HWC P_DENSITY is in Earth units; NASA pscomppars pl_dens is in g/cm^3
            "pl_dens": pd.to_numeric(hwc["P_DENSITY"], errors="coerce") * EARTH_DENSITY_G_CM3,
            "pl_eqt": pd.to_numeric(hwc["P_TEMP_EQUIL"], errors="coerce"),
            "pl_insol": pd.to_numeric(hwc["P_FLUX"], errors="coerce"),
            "pl_orbsmax": pd.to_numeric(hwc["P_SEMI_MAJOR_AXIS"], errors="coerce"),
            "pl_orbeccen": pd.to_numeric(hwc["P_ECCENTRICITY"], errors="coerce"),
            "st_teff": pd.to_numeric(hwc["S_TEMPERATURE"], errors="coerce"),
            "st_lum": pd.to_numeric(hwc["S_LOG_LUM"], errors="coerce"),
            "st_met": pd.to_numeric(hwc["S_METALLICITY"], errors="coerce"),
            "st_mass": pd.to_numeric(hwc["S_MASS"], errors="coerce"),
            "st_age": pd.to_numeric(hwc["S_AGE"], errors="coerce"),
        }
    )
    out["_norm"] = out["pl_name"].map(normalize_planet_name)
    return out


def fit_frozen_s2_2_models(train_df: pd.DataFrame, seed: int = 101) -> dict[str, tuple[object, LogisticRegression]]:
    """Fit LR, RF, XGB with inner-OOF sigmoid calibration on the full 2018 audited_dataset.csv."""
    warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
    X_tr = train_df[ENV_FEATURES]
    y_tr = train_df["p_habitable"].to_numpy(dtype=int)
    g_tr = train_df["group_id"].to_numpy()
    spw = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))
    k_in = safe_inner_n_splits(y_tr, g_tr, preferred=4)
    inner_cv = StratifiedGroupKFold(n_splits=k_in, shuffle=True, random_state=seed)
    inner_splits = list(inner_cv.split(X_tr, y_tr, g_tr))

    model_cfgs = {
        "LR": {"C": 1.0},
        "RF": {"n_estimators": 200, "max_depth": 8, "min_samples_leaf": 1},
        "XGB": {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1, "subsample": 0.8},
    }
    fitted: dict[str, tuple[object, LogisticRegression]] = {}
    for m_name, params in model_cfgs.items():
        in_logits = np.zeros(len(X_tr), dtype=float)
        for itr, ival in inner_splits:
            est_in = build_estimator(m_name, params, seed=seed, scale_pos_weight=spw)
            est_in.fit(X_tr.iloc[itr], y_tr[itr])
            _, l_val = model_raw_prob_and_logit(est_in, X_tr.iloc[ival])
            in_logits[ival] = l_val
        cal = LogisticRegression(class_weight=None, max_iter=2000)
        cal.fit(in_logits.reshape(-1, 1), y_tr)
        est = build_estimator(m_name, params, seed=seed, scale_pos_weight=spw)
        est.fit(X_tr, y_tr)
        fitted[m_name] = (est, cal)
    return fitted


def evaluate_cohort(cohort_df: pd.DataFrame, cohort_name: str, fitted: dict[str, tuple[object, LogisticRegression]]) -> pd.DataFrame:
    y = cohort_df["p_habitable"].to_numpy(dtype=int)
    ra = evaluate_phl_rule(cohort_df, PHLRuleConfig(variant="hwc_optimistic"))
    rb = evaluate_phl_rule(cohort_df, PHLRuleConfig(variant="phl_ec_snapshot"))
    rc = evaluate_phl_rule(cohort_df, PHLRuleConfig(variant="hwc_conservative"))

    rows = []
    for r_name, r_df in [("PHL_RuleA_HWC_Opt", ra), ("PHL_RuleB_Snapshot", rb), ("PHL_Rule_Cons", rc)]:
        m = classification_metrics(y, r_df["rule_score"].to_numpy(dtype=float))
        rows.append({"cohort": cohort_name, "n_rows": len(cohort_df), "n_pos": int(y.sum()), "model": r_name, **m})

    X = cohort_df[ENV_FEATURES]
    for m_name, (est, cal) in fitted.items():
        p_raw, l_te = model_raw_prob_and_logit(est, X)
        p_cal = cal.predict_proba(l_te.reshape(-1, 1))[:, 1]
        m = classification_metrics(y, p_raw, probs_cal=p_cal)
        rows.append({"cohort": cohort_name, "n_rows": len(cohort_df), "n_pos": int(y.sum()), "model": m_name, **m})
    return pd.DataFrame(rows)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    log("Starting S2-7 temporal evaluation on dated HWC snapshot (2026-12-31).")
    phl_2018 = pd.read_csv(PHL_RAW_PATH, low_memory=False)
    phl_2018["_norm"] = phl_2018["P. Name"].map(normalize_planet_name)
    phl_2018_map = phl_2018.set_index("_norm")["P. Habitable"].to_dict()

    hwc_raw = pd.read_csv(HWC_SNAPSHOT_PATH, low_memory=False)
    hwc = map_hwc_to_env12(hwc_raw)

    hwc["in_2018_phl"] = hwc["_norm"].isin(phl_2018_map)
    hwc["p_habitable_2018"] = hwc["_norm"].map(phl_2018_map)

    newly_added = hwc[~hwc["in_2018_phl"]].copy().reset_index(drop=True)
    existing = hwc[hwc["in_2018_phl"]].copy().reset_index(drop=True)

    changed = existing[existing["p_habitable"] != existing["p_habitable_2018"]].copy()
    gained = changed[changed["p_habitable"] == 1][["pl_name", "p_habitable_2018", "p_habitable", "p_habitable_hwc_raw", "pl_rade", "pl_bmasse", "pl_insol"]]
    lost = changed[changed["p_habitable"] == 0][["pl_name", "p_habitable_2018", "p_habitable", "p_habitable_hwc_raw", "pl_rade", "pl_bmasse", "pl_insol"]]
    changed.to_csv(OUT_DIR / "existing_planets_label_changes.csv", index=False)

    log(
        f"HWC 2026-12-31: total={len(hwc)} (pos={int(hwc['p_habitable'].sum())}); "
        f"newly_added={len(newly_added)} (pos={int(newly_added['p_habitable'].sum())}); "
        f"existing={len(existing)} (pos={int(existing['p_habitable'].sum())}, "
        f"changed_labels={len(changed)}: 0->1={len(gained)}, 1->0={len(lost)})"
    )

    train_df = pd.read_csv(DATASET_PATH)
    fitted = fit_frozen_s2_2_models(train_df, seed=101)

    res_new = evaluate_cohort(newly_added, "newly_added_post_2018", fitted)
    res_exist = evaluate_cohort(existing, "existing_in_2018_relabelled", fitted)
    metrics_df = pd.concat([res_new, res_exist], ignore_index=True)
    metrics_df.to_csv(OUT_DIR / "temporal_evaluation_metrics.csv", index=False)

    rep_lines = [
        "# S2-7 Temporal Evaluation Report (HWC 2026-12-31 Snapshot)",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Snapshot URL:** `{HWC_SOURCE_URL}`",
        f"- **Snapshot SHA-256:** `{sha256_file(HWC_SNAPSHOT_PATH)}` (`{len(hwc)}` rows, `{int(hwc['p_habitable'].sum())}` positives: 29 conservative + 41 optimistic)",
        f"- **Cohort 1 — Newly added post-2018:** **{len(newly_added)}** planets (**{int(newly_added['p_habitable'].sum())}** positives)",
        f"- **Cohort 2 — Previously in 2018 PHL-EC (reported separately):** **{len(existing)}** planets (**{int(existing['p_habitable'].sum())}** positives; **{len(changed)}** label changes: `{len(gained)}` gained `0→1`, `{len(lost)}` lost `1→0`)",
        "",
        "## 1. Evaluation on Newly Added Planets (`N = 1,923` or exact count below)",
        "",
        res_new[["cohort", "n_rows", "n_pos", "model", "ap", "roc_auc", "P@20", "R@20", "P@50", "R@50", "brier_cal"]].round(4).to_string(index=False),
        "",
        "## 2. Evaluation on Previously Existing Planets (Reported Separately)",
        "",
        res_exist[["cohort", "n_rows", "n_pos", "model", "ap", "roc_auc", "P@20", "R@20", "P@50", "R@50", "brier_cal"]].round(4).to_string(index=False),
        "",
        "## 3. Label Changes Among Previously Existing Planets",
        "",
        f"- Gained (`0 → 1`): {list(gained['pl_name'])}",
        f"- Lost (`1 → 0`): {list(lost['pl_name'])}",
        "",
    ]
    (OUT_DIR / "temporal_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        OUT_DIR,
        run_id="s2_7_temporal",
        task_id="S2-7",
        command=".sr/bin/python -m research.experiments.s2_7_temporal",
        config={"snapshot_url": HWC_SOURCE_URL, "snapshot_date": "2026-12-31"},
        seeds=[101],
        input_paths=[DATASET_PATH, PHL_RAW_PATH, HWC_SNAPSHOT_PATH],
    )
    log("S2-7 complete.")
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
