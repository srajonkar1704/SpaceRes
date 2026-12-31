"""S2-4: Active learning at equal planet budgets (250 planets revealed).

Implements frozen METHODOLOGY.md (§7):
- 30 shared-pool seeds (group_id StratifiedGroupKFold 20% initial pool, >= 3 pos groups).
- 10 rounds x 25 planets/round = 250 planets revealed per strategy (exact planet-budget equality).
- Strategies: Random, Uncertainty (LR), Highest-Score-First (LR), PHL_RuleA (hwc_optimistic), PHL_RuleB (phl_ec_snapshot).
- Reports newly discovered positives & positive systems SEPARATELY from the starting pool.
- Paired sign-flip permutation tests + bootstrap CIs + Holm-Bonferroni correction.
"""

from __future__ import annotations

import argparse
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from research.cv import holm_bonferroni, verify_group_disjoint
from research.dataset import ENV_FEATURES
from research.phl_rule import PHLRuleConfig, evaluate_phl_rule
from research.utils import BASE_DIR, write_run_manifest


DATASET_PATH = BASE_DIR / "results" / "runs" / "s2_1_dataset_build" / "audited_dataset.csv"
STRATEGIES = ["Random", "Uncertainty", "HighestScore", "PHL_RuleA", "PHL_RuleB"]


def _make_lr(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=3000, class_weight="balanced", random_state=seed)),
        ]
    )


def _find_valid_seeds(df: pd.DataFrame, n_sims: int, start_seed: int = 201) -> list[int]:
    seeds: list[int] = []
    cand = start_seed
    y = df["p_habitable"].to_numpy(dtype=int)
    groups = df["group_id"].to_numpy()
    while len(seeds) < n_sims:
        cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=cand)
        unl_idx, init_idx = next(cv.split(df, y, groups))
        verify_group_disjoint(groups[unl_idx], groups[init_idx])
        init_df = df.iloc[init_idx]
        pos_groups = int(init_df.loc[init_df["p_habitable"] == 1, "group_id"].nunique())
        if init_df["p_habitable"].nunique() == 2 and pos_groups >= 3:
            seeds.append(cand)
        cand += 1
    return seeds


def _run_one_sim(
    sim_num: int,
    seed: int,
    df: pd.DataFrame,
    rule_a_scores: np.ndarray,
    rule_b_scores: np.ndarray,
    batch_size: int,
    n_rounds: int,
) -> list[dict[str, Any]]:
    warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
    y = df["p_habitable"].to_numpy(dtype=int)
    groups = df["group_id"].to_numpy()

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    unl_idx, init_idx = next(cv.split(df, y, groups))
    verify_group_disjoint(groups[unl_idx], groups[init_idx])

    init_pos_planets = int(y[init_idx].sum())
    init_pos_groups = int(df.iloc[init_idx].loc[df.iloc[init_idx]["p_habitable"] == 1, "group_id"].nunique())
    init_total_planets = int(len(init_idx))

    rows: list[dict[str, Any]] = []
    for strat in STRATEGIES:
        rng = np.random.default_rng(seed)
        labeled_mask = np.zeros(len(df), dtype=bool)
        labeled_mask[init_idx] = True
        acquired_order: list[int] = []

        for rnd in range(1, n_rounds + 1):
            unl_pool = np.where(~labeled_mask)[0]
            if strat == "Random":
                chosen = rng.choice(unl_pool, size=batch_size, replace=False)
            elif strat in ("Uncertainty", "HighestScore"):
                model = _make_lr(seed)
                model.fit(df.iloc[labeled_mask][ENV_FEATURES], y[labeled_mask])
                probs = model.predict_proba(df.iloc[unl_pool][ENV_FEATURES])[:, 1]
                if strat == "Uncertainty":
                    acq = 1.0 - 2.0 * np.abs(probs - 0.5)
                else:
                    acq = probs
                top_pos = np.argsort(-acq, kind="mergesort")[:batch_size]
                chosen = unl_pool[top_pos]
            elif strat == "PHL_RuleA":
                acq = rule_a_scores[unl_pool]
                top_pos = np.argsort(-acq, kind="mergesort")[:batch_size]
                chosen = unl_pool[top_pos]
            elif strat == "PHL_RuleB":
                acq = rule_b_scores[unl_pool]
                top_pos = np.argsort(-acq, kind="mergesort")[:batch_size]
                chosen = unl_pool[top_pos]
            else:
                raise ValueError(f"Unknown strategy: {strat}")

            labeled_mask[chosen] = True
            acquired_order.extend(chosen.tolist())

            acq_arr = np.array(acquired_order, dtype=int)
            newly_found_pos = int(y[acq_arr].sum())
            newly_found_pos_groups = int(
                df.iloc[acq_arr].loc[df.iloc[acq_arr]["p_habitable"] == 1, "group_id"].nunique()
            )
            systems_revealed = int(df.iloc[acq_arr]["group_id"].nunique())

            rows.append(
                {
                    "simulation": sim_num,
                    "seed": seed,
                    "strategy": strat,
                    "round": rnd,
                    "planets_revealed": rnd * batch_size,
                    "systems_revealed": systems_revealed,
                    "init_planets": init_total_planets,
                    "init_pos_planets": init_pos_planets,
                    "init_pos_groups": init_pos_groups,
                    "newly_found_positives": newly_found_pos,
                    "newly_found_pos_systems": newly_found_pos_groups,
                    "cumulative_positives_incl_init": init_pos_planets + newly_found_pos,
                }
            )
    return rows


def paired_sign_flip_pvalue(diffs: np.ndarray, n_perm: int = 10000, seed: int = 42) -> float:
    """Two-sided exact/Monte Carlo paired sign-flip permutation p-value."""
    diffs = np.asarray(diffs, dtype=float)
    obs = abs(float(diffs.mean()))
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(diffs)))
    perm_means = np.abs((signs * diffs).mean(axis=1))
    return float((np.sum(perm_means >= obs) + 1) / (n_perm + 1))


def run_active_learning(
    df: pd.DataFrame,
    n_sims: int,
    batch_size: int,
    n_rounds: int,
    out_dir: Path,
    run_id: str,
    command: str,
    smoke: bool = False,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    total_budget = batch_size * n_rounds
    seeds = _find_valid_seeds(df, n_sims=n_sims, start_seed=201)
    log(f"Starting {run_id}: n_sims={n_sims}, budget={total_budget} planets ({n_rounds}x{batch_size}), seeds={seeds}")

    rule_a = evaluate_phl_rule(df, PHLRuleConfig(variant="hwc_optimistic"))["rule_score"].to_numpy(dtype=float)
    rule_b = evaluate_phl_rule(df, PHLRuleConfig(variant="phl_ec_snapshot"))["rule_score"].to_numpy(dtype=float)

    results_list = Parallel(n_jobs=-1, verbose=10)(
        delayed(_run_one_sim)(sim_num, seed, df, rule_a, rule_b, batch_size, n_rounds)
        for sim_num, seed in enumerate(seeds, start=1)
    )
    all_rows = [r for sub in results_list for r in sub]
    res_df = pd.DataFrame(all_rows)
    res_df.to_csv(out_dir / "al_round_results.csv", index=False)

    # Verify strict equal budget in planets revealed across all strategies
    budget_check = res_df[res_df["round"] == n_rounds].groupby("strategy")["planets_revealed"].unique().to_dict()
    for strat, vals in budget_check.items():
        assert list(vals) == [total_budget], f"Budget mismatch for {strat}: {vals}"

    # Curve summary at every round
    curve_df = (
        res_df.groupby(["strategy", "planets_revealed"], as_index=False)
        .agg(
            newly_found_pos_mean=("newly_found_positives", "mean"),
            newly_found_pos_sd=("newly_found_positives", "std"),
            newly_found_pos_sys_mean=("newly_found_pos_systems", "mean"),
            systems_revealed_mean=("systems_revealed", "mean"),
            systems_revealed_sd=("systems_revealed", "std"),
            cum_pos_incl_init_mean=("cumulative_positives_incl_init", "mean"),
        )
    )
    curve_df.to_csv(out_dir / "al_curve_summary.csv", index=False)

    # Final budget paired comparisons
    final_df = res_df[res_df["planets_revealed"] == total_budget].copy()
    piv_pos = final_df.pivot(index="simulation", columns="strategy", values="newly_found_positives")
    piv_sys = final_df.pivot(index="simulation", columns="strategy", values="newly_found_pos_systems")

    contrasts = [
        ("Uncertainty", "Random"),
        ("Uncertainty", "HighestScore"),
        ("Uncertainty", "PHL_RuleA"),
        ("Uncertainty", "PHL_RuleB"),
        ("HighestScore", "PHL_RuleA"),
        ("HighestScore", "PHL_RuleB"),
        ("PHL_RuleA", "Random"),
        ("PHL_RuleB", "Random"),
    ]

    boot_rng = np.random.default_rng(42)
    pair_rows = []
    raw_pvals = []
    for s_a, s_b in contrasts:
        diffs = (piv_pos[s_a] - piv_pos[s_b]).to_numpy(dtype=float)
        diffs_sys = (piv_sys[s_a] - piv_sys[s_b]).to_numpy(dtype=float)
        boot_means = [boot_rng.choice(diffs, size=len(diffs), replace=True).mean() for _ in range(5000)]
        ci_lo, ci_hi = np.percentile(boot_means, [2.5, 97.5])
        pval = paired_sign_flip_pvalue(diffs, n_perm=10000, seed=42)
        raw_pvals.append(pval)
        pair_rows.append(
            {
                "strategy_a": s_a,
                "strategy_b": s_b,
                "mean_diff_new_pos": float(diffs.mean()),
                "sd_diff_new_pos": float(diffs.std(ddof=1)) if len(diffs) > 1 else 0.0,
                "median_diff_new_pos": float(np.median(diffs)),
                "boot_ci95_low": float(ci_lo),
                "boot_ci95_high": float(ci_hi),
                "mean_diff_new_pos_sys": float(diffs_sys.mean()),
                "wins_a": int((diffs > 0).sum()),
                "ties": int((diffs == 0).sum()),
                "wins_b": int((diffs < 0).sum()),
                "perm_p_raw": pval,
            }
        )

    holm_p = holm_bonferroni(raw_pvals)
    for row, hp in zip(pair_rows, holm_p):
        row["perm_p_holm"] = hp
    pair_df = pd.DataFrame(pair_rows)
    pair_df.to_csv(out_dir / "al_paired_comparisons.csv", index=False)

    final_summary = curve_df[curve_df["planets_revealed"] == total_budget].sort_values(
        "newly_found_pos_mean", ascending=False
    )

    rep_lines = [
        f"# {run_id} Active Learning Report (Equal Budget = {total_budget} Planets)",
        "",
        f"- **Generated (UTC):** {datetime.now(tz=timezone.utc).isoformat()}",
        f"- **Command:** `{command}`",
        f"- **Simulations:** {n_sims} shared-pool seeds (`{seeds[0]}..{seeds[-1]}`); 20% initial pool (`mean init positives = {final_df['init_pos_planets'].mean():.2f}`).",
        f"- **Note:** All {n_sims} simulations reuse one underlying catalogue (`audited_dataset.csv`), so CIs/p-values reflect split/seed consistency rather than independent catalogues.",
        "",
        f"## Final Discovery at {total_budget} Planets Revealed (Newly Found Only)",
        "",
        final_summary.round(3).to_string(index=False),
        "",
        "## Paired Strategy Comparisons (Newly Discovered Positives)",
        "",
        pair_df.round(4).to_string(index=False),
        "",
    ]
    (out_dir / "al_report.md").write_text("\n".join(rep_lines), encoding="utf-8")

    write_run_manifest(
        out_dir,
        run_id=run_id,
        task_id="S2-4",
        command=command,
        config={"n_sims": n_sims, "batch_size": batch_size, "n_rounds": n_rounds, "total_budget": total_budget, "smoke": smoke},
        seeds=seeds,
        input_paths=[DATASET_PATH],
    )
    log(f"{run_id} complete.")
    (out_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="S2-4 Active Learning at Equal Planet Budgets")
    parser.add_argument("--smoke", action="store_true", help="Run 3-seed smoke test.")
    args = parser.parse_args()

    df = pd.read_csv(DATASET_PATH)
    if args.smoke:
        run_active_learning(
            df=df,
            n_sims=3,
            batch_size=25,
            n_rounds=10,
            out_dir=BASE_DIR / "results" / "runs" / "s2_4_smoke",
            run_id="s2_4_smoke",
            command=".sr/bin/python -m research.experiments.s2_4_active_learning --smoke",
            smoke=True,
        )
    else:
        run_active_learning(
            df=df,
            n_sims=30,
            batch_size=25,
            n_rounds=10,
            out_dir=BASE_DIR / "results" / "runs" / "s2_4_active_learning",
            run_id="s2_4_active_learning",
            command=".sr/bin/python -m research.experiments.s2_4_active_learning",
            smoke=False,
        )


if __name__ == "__main__":
    main()
