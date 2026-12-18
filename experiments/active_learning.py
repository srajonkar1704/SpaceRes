# ==========================================
# REPEATED ACTIVE LEARNING EXPERIMENT
# 30 PAIRED SIMULATIONS
# ==========================================

import numpy as np
import pandas as pd

from pathlib import Path

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR / "data" / "processed" / "matched_data.csv"
)

RESULTS_DIR = (
    BASE_DIR / "results" / "active_learning"
)

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

N_SIMULATIONS = 30
BATCH_SIZE = 10
TOTAL_BUDGET = 50
N_ROUNDS = TOTAL_BUDGET // BATCH_SIZE

BASE_SEED = 42


# ==========================================
# 2. LOAD DATA
# ==========================================

matched_data = pd.read_csv(DATA_PATH)

print("Dataset shape:", matched_data.shape)

print("\nTarget distribution:")
print(matched_data["p_habitable"].value_counts())

print("\nUnique planetary systems:")
print(matched_data["hostname"].nunique())


# ==========================================
# 3. DEFINE FEATURES
# ==========================================

environmental_features = [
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
    "st_age"
]


# ==========================================
# 4. MODEL
# ==========================================

def create_model(seed):

    return Pipeline([

        ("imputer", SimpleImputer(strategy="median")),

        ("scaler", StandardScaler()),

        ("classifier", LogisticRegression(
            max_iter=3000,
            class_weight="balanced",
            random_state=seed
        ))

    ])


# ==========================================
# 5. FIXED DEVELOPMENT / TEST SPLIT
# ==========================================

y = matched_data["p_habitable"]
groups = matched_data["hostname"]

outer_cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

development_idx, test_idx = next(
    outer_cv.split(
        matched_data,
        y,
        groups
    )
)

development_data = matched_data.iloc[
    development_idx
].copy()

test_data = matched_data.iloc[
    test_idx
].copy()

print("\nDevelopment dataset:", development_data.shape)
print("Test dataset:", test_data.shape)

print("\nDevelopment labels:")
print(development_data["p_habitable"].value_counts())

print("\nTest labels:")
print(test_data["p_habitable"].value_counts())

assert set(development_data["hostname"]).isdisjoint(
    set(test_data["hostname"])
)

print("\nTest set remains separate from active learning.")


# ==========================================
# 6. FIND 30 VALID INITIAL SPLITS
# ==========================================

simulation_seeds = []

candidate_seed = BASE_SEED

while len(simulation_seeds) < N_SIMULATIONS:

    initial_cv = StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=candidate_seed
    )

    unlabeled_idx, initial_idx = next(
        initial_cv.split(
            development_data,
            development_data["p_habitable"],
            development_data["hostname"]
        )
    )

    initial_data = development_data.iloc[
        initial_idx
    ]

    positive_systems = initial_data.loc[
        initial_data["p_habitable"] == 1,
        "hostname"
    ].nunique()

    # Require at least two positive systems
    # so the model has positive examples to learn from.
    if (
        initial_data["p_habitable"].nunique() == 2
        and positive_systems >= 2
    ):
        simulation_seeds.append(candidate_seed)

    candidate_seed += 1

print("\nValid simulation seeds:")
print(simulation_seeds)

print("\nNumber of simulations:", len(simulation_seeds))


# ==========================================
# 7. STORAGE
# ==========================================

all_results = []


# ==========================================
# 8. RUN 30 PAIRED SIMULATIONS
# ==========================================

for simulation_number, seed in enumerate(
    simulation_seeds,
    start=1
):

    print("\n" + "=" * 55)
    print(f"SIMULATION {simulation_number}/{N_SIMULATIONS}")
    print("Seed:", seed)
    print("=" * 55)

    # --------------------------------------
    # Create initial labeled/unlabeled pools
    # --------------------------------------

    initial_cv = StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=seed
    )

    unlabeled_idx, initial_idx = next(
        initial_cv.split(
            development_data,
            development_data["p_habitable"],
            development_data["hostname"]
        )
    )

    initial_labeled_data = development_data.iloc[
        initial_idx
    ].copy()

    unlabeled_data = development_data.iloc[
        unlabeled_idx
    ].copy()

    # Separate features from hidden labels
    unlabeled_features = unlabeled_data.drop(
        columns=["p_habitable"]
    ).copy()

    oracle_labels = unlabeled_data[
        ["p_habitable"]
    ].copy()

    # Same initial data for both strategies
    random_labeled_data = initial_labeled_data.copy()

    uncertainty_labeled_data = initial_labeled_data.copy()

    random_unlabeled_features = unlabeled_features.copy()

    uncertainty_unlabeled_features = unlabeled_features.copy()

    # Independent random generator for this simulation
    rng = np.random.default_rng(seed)

    # --------------------------------------
    # RANDOM SAMPLING
    # --------------------------------------

    random_history = []

    for round_number in range(1, N_ROUNDS + 1):

        available_systems = (
            random_unlabeled_features["hostname"]
            .unique()
            .tolist()
        )

        selected_systems = rng.choice(
            available_systems,
            size=BATCH_SIZE,
            replace=False
        ).tolist()

        # Select feature records
        newly_selected = random_unlabeled_features[
            random_unlabeled_features["hostname"].isin(
                selected_systems
            )
        ].copy()

        # Reveal labels only after selection
        newly_labeled = newly_selected.join(
            oracle_labels,
            how="left"
        )

        # Update labeled data
        random_labeled_data = pd.concat(
            [
                random_labeled_data,
                newly_labeled
            ],
            ignore_index=True
        )

        # Remove selected systems
        random_unlabeled_features = (
            random_unlabeled_features[
                ~random_unlabeled_features["hostname"].isin(
                    selected_systems
                )
            ]
        )

        # Discovery statistics
        discovered_positives = int(
            newly_labeled["p_habitable"].sum()
        )

        discovered_positive_systems = (
            newly_labeled.loc[
                newly_labeled["p_habitable"] == 1,
                "hostname"
            ].nunique()
        )

        cumulative_positives = int(
            random_labeled_data["p_habitable"].sum()
        )

        cumulative_positive_systems = (
            random_labeled_data.loc[
                random_labeled_data["p_habitable"] == 1,
                "hostname"
            ].nunique()
        )

        records_acquired = (
            len(random_labeled_data)
            - len(initial_labeled_data)
        )

        random_history.append({

            "simulation": simulation_number,
            "seed": seed,
            "strategy": "Random",
            "round": round_number,
            "systems_acquired": round_number * BATCH_SIZE,
            "records_acquired": records_acquired,
            "positives_discovered": discovered_positives,
            "positive_systems_discovered": int(
                discovered_positive_systems
            ),
            "cumulative_positives": cumulative_positives,
            "cumulative_positive_systems": int(
                cumulative_positive_systems
            )

        })

    # --------------------------------------
    # UNCERTAINTY SAMPLING
    # --------------------------------------

    uncertainty_history = []

    for round_number in range(1, N_ROUNDS + 1):

        # Train model on currently labeled data
        model = create_model(seed)

        model.fit(
            uncertainty_labeled_data[
                environmental_features
            ],
            uncertainty_labeled_data["p_habitable"]
        )

        # Predict probabilities for unlabeled records
        probabilities = model.predict_proba(
            uncertainty_unlabeled_features[
                environmental_features
            ]
        )[:, 1]

        # Calculate uncertainty
        uncertainty_scores = (
            1 - 2 * np.abs(probabilities - 0.5)
        )

        scored_data = uncertainty_unlabeled_features.copy()

        scored_data["uncertainty"] = uncertainty_scores

        # Average uncertainty within each planetary system
        system_scores = (
            scored_data
            .groupby("hostname")["uncertainty"]
            .mean()
            .sort_values(ascending=False)
        )

        # Select most uncertain systems
        selected_systems = system_scores.head(
            BATCH_SIZE
        ).index.tolist()

        # Select feature records
        newly_selected = uncertainty_unlabeled_features[
            uncertainty_unlabeled_features["hostname"].isin(
                selected_systems
            )
        ].copy()

        # Reveal labels only after selection
        newly_labeled = newly_selected.join(
            oracle_labels,
            how="left"
        )

        # Update labeled data
        uncertainty_labeled_data = pd.concat(
            [
                uncertainty_labeled_data,
                newly_labeled
            ],
            ignore_index=True
        )

        # Remove selected systems
        uncertainty_unlabeled_features = (
            uncertainty_unlabeled_features[
                ~uncertainty_unlabeled_features["hostname"].isin(
                    selected_systems
                )
            ]
        )

        # Discovery statistics
        discovered_positives = int(
            newly_labeled["p_habitable"].sum()
        )

        discovered_positive_systems = (
            newly_labeled.loc[
                newly_labeled["p_habitable"] == 1,
                "hostname"
            ].nunique()
        )

        cumulative_positives = int(
            uncertainty_labeled_data["p_habitable"].sum()
        )

        cumulative_positive_systems = (
            uncertainty_labeled_data.loc[
                uncertainty_labeled_data["p_habitable"] == 1,
                "hostname"
            ].nunique()
        )

        records_acquired = (
            len(uncertainty_labeled_data)
            - len(initial_labeled_data)
        )

        uncertainty_history.append({

            "simulation": simulation_number,
            "seed": seed,
            "strategy": "Uncertainty",
            "round": round_number,
            "systems_acquired": round_number * BATCH_SIZE,
            "records_acquired": records_acquired,
            "positives_discovered": discovered_positives,
            "positive_systems_discovered": int(
                discovered_positive_systems
            ),
            "cumulative_positives": cumulative_positives,
            "cumulative_positive_systems": int(
                cumulative_positive_systems
            )

        })

    # --------------------------------------
    # Store both strategies
    # --------------------------------------

    all_results.extend(random_history)
    all_results.extend(uncertainty_history)

    print("\nSimulation completed:", simulation_number)

    print(
        "Random positive systems discovered:",
        sum(
            x["positive_systems_discovered"]
            for x in random_history
        )
    )

    print(
        "Uncertainty positive systems discovered:",
        sum(
            x["positive_systems_discovered"]
            for x in uncertainty_history
        )
    )


# ==========================================
# 9. COMBINE RESULTS
# ==========================================

results = pd.DataFrame(all_results)

print("\n========== ALL SIMULATION RESULTS ==========")

print(results.head(10).to_string(index=False))


# ==========================================
# 10. SAVE RAW RESULTS
# ==========================================

results.to_csv(
    RESULTS_DIR / "repeated_simulation_results.csv",
    index=False
)


# ==========================================
# 11. AGGREGATE RESULTS
# ==========================================

metrics = [
    "records_acquired",
    "positives_discovered",
    "positive_systems_discovered",
    "cumulative_positives",
    "cumulative_positive_systems"
]

summary = (
    results
    .groupby(["strategy", "systems_acquired"])[metrics]
    .agg(["mean", "std"])
)

print("\n========== AGGREGATED RESULTS ==========")

print(summary.round(3).to_string())


# ==========================================
# 12. FINAL 50-SYSTEM COMPARISON
# ==========================================

final_results = results[
    results["systems_acquired"] == TOTAL_BUDGET
]

final_comparison = (
    final_results
    .groupby("strategy")[
        [
            "records_acquired",
            "cumulative_positives",
            "cumulative_positive_systems"
        ]
    ]
    .agg(["mean", "std", "median"])
)

print("\n========== FINAL COMPARISON ==========")

print(final_comparison.round(3).to_string())


# ==========================================
# 13. PAIRED DIFFERENCE ANALYSIS
# ==========================================

paired = final_results.pivot(
    index="simulation",
    columns="strategy",
    values="cumulative_positive_systems"
)

paired["uncertainty_minus_random"] = (
    paired["Uncertainty"] - paired["Random"]
)

print("\n========== PAIRED DIFFERENCES ==========")

print(
    paired["uncertainty_minus_random"].describe().round(3)
)

print(
    "\nSimulations where uncertainty found more systems:",
    int(
        (
            paired["uncertainty_minus_random"] > 0
        ).sum()
    )
)

print(
    "Simulations with equal discoveries:",
    int(
        (
            paired["uncertainty_minus_random"] == 0
        ).sum()
    )
)

print(
    "Simulations where random found more systems:",
    int(
        (
            paired["uncertainty_minus_random"] < 0
        ).sum()
    )
)


# ==========================================
# 14. SAVE SUMMARY FILES
# ==========================================

summary.to_csv(
    RESULTS_DIR / "repeated_simulation_summary.csv"
)

final_comparison.to_csv(
    RESULTS_DIR / "final_strategy_comparison.csv"
)

paired.to_csv(
    RESULTS_DIR / "paired_system_discovery_differences.csv"
)

print("\nAll experiment results saved to:")
print(RESULTS_DIR)

print("\nREPEATED ACTIVE LEARNING EXPERIMENT COMPLETE.")


import pandas as pd
import numpy as np

from scipy.stats import wilcoxon

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS_DIR = BASE_DIR / "results" / "active_learning"

results = pd.read_csv(
    RESULTS_DIR / "repeated_simulation_results.csv"
)

final_results = results[
    results["systems_acquired"] == 50
]

paired = final_results.pivot(
    index="simulation",
    columns="strategy",
    values="cumulative_positive_systems"
)

differences = (
    paired["Uncertainty"] - paired["Random"]
)

# Wilcoxon signed-rank test
test_statistic, p_value = wilcoxon(
    paired["Uncertainty"],
    paired["Random"],
    alternative="greater"
)

# Bootstrap confidence interval
rng = np.random.default_rng(42)

bootstrap_means = []

for _ in range(10000):

    sample = rng.choice(
        differences.to_numpy(),
        size=len(differences),
        replace=True
    )

    bootstrap_means.append(sample.mean())

lower, upper = np.percentile(
    bootstrap_means,
    [2.5, 97.5]
)

print("\n========== STATISTICAL ANALYSIS ==========")

print("Mean paired difference:", differences.mean())

print("Median paired difference:", differences.median())

print("Wilcoxon statistic:", test_statistic)

print("Wilcoxon p-value:", p_value)

print("95% bootstrap CI:", (lower, upper))

print(
    "Uncertainty better:",
    (differences > 0).sum()
)

print(
    "Equal:",
    (differences == 0).sum()
)

print(
    "Random better:",
    (differences < 0).sum()
)