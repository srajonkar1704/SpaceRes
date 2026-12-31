"""Unit tests for host-star group separation and statistical helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.model_selection import StratifiedGroupKFold

from research.cv import (
    holm_bonferroni,
    nadeau_bengio_corrected_ttest,
    safe_inner_n_splits,
    verify_group_disjoint,
)
from research.dataset import normalize_group_id


def test_verify_group_disjoint_detects_overlap() -> None:
    verify_group_disjoint(pd.Series(["StarA", "StarB"]), pd.Series(["StarC", "StarD"]))
    with pytest.raises(AssertionError, match="Group leakage"):
        verify_group_disjoint(pd.Series(["StarA", "StarB"]), pd.Series(["StarB", "StarC"]))


def test_multistar_group_id_prevents_split_leakage() -> None:
    df = pd.DataFrame(
        [
            {"pl_name": "WASP-94 A b", "hostname": "WASP-94 A", "y": 1},
            {"pl_name": "WASP-94 B b", "hostname": "WASP-94 B", "y": 0},
            {"pl_name": "Star 1 b", "hostname": "Star 1", "y": 1},
            {"pl_name": "Star 2 b", "hostname": "Star 2", "y": 0},
            {"pl_name": "Star 3 b", "hostname": "Star 3", "y": 1},
            {"pl_name": "Star 4 b", "hostname": "Star 4", "y": 0},
            {"pl_name": "Star 5 b", "hostname": "Star 5", "y": 0},
            {"pl_name": "Star 6 b", "hostname": "Star 6", "y": 0},
        ]
    )
    df["group_id"] = df["hostname"].map(normalize_group_id)
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42)
    for tr_idx, te_idx in cv.split(df, df["y"], df["group_id"]):
        verify_group_disjoint(df.iloc[tr_idx]["group_id"], df.iloc[te_idx]["group_id"])


def test_safe_inner_splits_and_stats_helpers() -> None:
    assert safe_inner_n_splits(np.array([1, 1, 1, 1, 0, 0]), np.array(["a", "b", "c", "d", "e", "f"]), 4) == 4
    assert safe_inner_n_splits(np.array([1, 1, 1, 0, 0, 0]), np.array(["a", "b", "c", "d", "e", "f"]), 4) == 3

    adj = holm_bonferroni([0.005, 0.02, 0.5])
    assert adj == pytest.approx([0.015, 0.04, 0.5])

    res = nadeau_bengio_corrected_ttest(np.array([0.05, 0.06, 0.04, 0.05]), n_train=800, n_test=200)
    assert res["mean_diff"] == pytest.approx(0.05)
    assert 0.0 < res["p_value_two_sided"] < 1.0
