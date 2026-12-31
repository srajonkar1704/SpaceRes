"""Host-star grouped repeated nested CV, calibration, and statistical testing utilities."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import t as student_t
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 5) -> float:
    """Compute Expected Calibration Error across quantile bins."""
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    qs = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(y_prob, qs))
    if len(edges) <= 1:
        return float(abs(y_true.mean() - y_prob.mean()))
    ece = 0.0
    n = len(y_true)
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        if i == len(edges) - 2:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        if mask.any():
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(ece)


def precision_recall_at_k(y_true: np.ndarray, scores: np.ndarray, ks: tuple[int, ...] = (10, 20, 50, 100)) -> dict[str, float]:
    """Compute Precision@K and Recall@K with deterministic tie handling."""
    y_true = np.asarray(y_true, dtype=int)
    scores = np.asarray(scores, dtype=float)
    total_pos = int(y_true.sum())
    order = np.argsort(-scores, kind="mergesort")
    out: dict[str, float] = {}
    for k in ks:
        k_eff = min(k, len(y_true))
        pos_k = int(y_true[order[:k_eff]].sum())
        out[f"P@{k}"] = pos_k / k_eff if k_eff > 0 else 0.0
        out[f"R@{k}"] = pos_k / total_pos if total_pos > 0 else 0.0
    return out


def classification_metrics(y_true: np.ndarray, scores: np.ndarray, probs_cal: np.ndarray | None = None) -> dict[str, float]:
    """Compute primary (AP) and secondary ranking/calibration metrics."""
    y_true = np.asarray(y_true, dtype=int)
    scores = np.asarray(scores, dtype=float)
    out: dict[str, float] = {
        "ap": float(average_precision_score(y_true, scores)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "brier_raw": float(brier_score_loss(y_true, np.clip(scores, 0.0, 1.0))),
    }
    out.update(precision_recall_at_k(y_true, scores))
    if probs_cal is not None:
        p = np.clip(np.asarray(probs_cal, dtype=float), 1e-15, 1.0 - 1e-15)
        out["brier_cal"] = float(brier_score_loss(y_true, p))
        out["log_loss_cal"] = float(log_loss(y_true, p))
        out["ece_cal"] = compute_ece(y_true, p, n_bins=5)
    return out


def safe_inner_n_splits(y_train: np.ndarray, groups_train: np.ndarray, preferred: int = 4) -> int:
    """Return `preferred` inner splits if >= `preferred` positive groups exist, else fall back to 3 (or 2)."""
    pos_groups = pd.Series(groups_train)[np.asarray(y_train) == 1].nunique()
    if pos_groups >= preferred:
        return preferred
    if pos_groups >= 3:
        return 3
    return max(2, int(pos_groups))


def verify_group_disjoint(groups_a: np.ndarray | pd.Series, groups_b: np.ndarray | pd.Series) -> None:
    """Raise AssertionError if two splits share any group_id."""
    overlap = set(groups_a) & set(groups_b)
    if overlap:
        raise AssertionError(f"Group leakage detected across {len(overlap)} groups: {sorted(overlap)[:5]}")


def host_stratified_block_bootstrap_diff(
    y_true: np.ndarray,
    groups: np.ndarray,
    scores_a: np.ndarray,
    scores_b: np.ndarray,
    *,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict[str, float]:
    """Host-system stratified block bootstrap for delta_AP = AP(A) - AP(B)."""
    y_true = np.asarray(y_true, dtype=int)
    groups = np.asarray(groups)
    scores_a = np.asarray(scores_a, dtype=float)
    scores_b = np.asarray(scores_b, dtype=float)

    df = pd.DataFrame({"y": y_true, "g": groups, "a": scores_a, "b": scores_b})
    g_pos_flag = df.groupby("g")["y"].max()
    pos_hosts = g_pos_flag[g_pos_flag == 1].index.to_numpy()
    neg_hosts = g_pos_flag[g_pos_flag == 0].index.to_numpy()
    host_to_idx = {g: idx.to_numpy() for g, idx in df.groupby("g").groups.items()}

    rng = np.random.default_rng(seed)
    deltas = np.empty(n_boot, dtype=float)
    for b_i in range(n_boot):
        s_pos = rng.choice(pos_hosts, size=len(pos_hosts), replace=True)
        s_neg = rng.choice(neg_hosts, size=len(neg_hosts), replace=True)
        idx = np.concatenate([host_to_idx[h] for h in np.concatenate([s_pos, s_neg])])
        deltas[b_i] = average_precision_score(y_true[idx], scores_a[idx]) - average_precision_score(y_true[idx], scores_b[idx])

    obs = float(average_precision_score(y_true, scores_a) - average_precision_score(y_true, scores_b))
    ci_lo, ci_hi = np.percentile(deltas, [2.5, 97.5])
    return {
        "delta_ap_obs": obs,
        "boot_mean": float(deltas.mean()),
        "ci_95_low": float(ci_lo),
        "ci_95_high": float(ci_hi),
    }


def nadeau_bengio_corrected_ttest(diffs: np.ndarray, n_train: float, n_test: float) -> dict[str, float]:
    """Nadeau & Bengio (2003) corrected resampled t-test for repeated CV folds."""
    diffs = np.asarray(diffs, dtype=float)
    k = len(diffs)
    mean_d = float(diffs.mean())
    var_d = float(diffs.var(ddof=1))
    corr_var = ((1.0 / k) + (n_test / n_train)) * var_d
    if corr_var <= 0.0:
        return {"mean_diff": mean_d, "t_stat": 0.0, "p_value_two_sided": 1.0, "df": k - 1}
    t_stat = mean_d / math.sqrt(corr_var)
    p_val = float(2.0 * student_t.sf(abs(t_stat), df=k - 1))
    return {"mean_diff": mean_d, "t_stat": float(t_stat), "p_value_two_sided": p_val, "df": k - 1}


def holm_bonferroni(p_values: list[float]) -> list[float]:
    """Apply Holm-Bonferroni step-down adjustment to a list of p-values."""
    m = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, (m - rank) * float(p_values[idx]))
        running_max = max(running_max, adj)
        adjusted[idx] = running_max
    return adjusted.tolist()
