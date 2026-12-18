import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path


# ==========================================
# 1. PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

EVAL_DIR = BASE_DIR / "results" / "final_evaluation"

AL_DIR = BASE_DIR / "results" / "active_learning"

FIG_DIR = BASE_DIR / "results" / "final_figures"

FIG_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. LOAD RESULTS
# ==========================================

metrics = pd.read_csv(
    EVAL_DIR / "test_evaluation_metrics.csv"
)

top_k = pd.read_csv(
    EVAL_DIR / "test_top_k_results.csv"
)

active = pd.read_csv(
    AL_DIR / "repeated_simulation_results.csv"
)


# ==========================================
# 3. FIGURE 1: AVERAGE PRECISION
# ==========================================

plt.figure(figsize=(8, 5))

plt.bar(
    metrics["Model"],
    metrics["Average Precision"]
)

plt.ylabel("Average Precision")
plt.xlabel("Model")
plt.title("Final Test-Set Average Precision")

plt.tight_layout()

plt.savefig(
    FIG_DIR / "average_precision_comparison.png",
    dpi=300
)

plt.close()


# ==========================================
# 4. FIGURE 2: TOP-K PRECISION
# ==========================================

plt.figure(figsize=(8, 5))

for model in top_k["Model"].unique():

    subset = top_k[
        top_k["Model"] == model
    ]

    plt.plot(
        subset["K"],
        subset["Precision@K"],
        marker="o",
        label=model
    )

plt.xlabel("Number of Prioritized Candidates (K)")
plt.ylabel("Precision@K")

plt.title("Top-K Candidate Prioritization")

plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()

plt.savefig(
    FIG_DIR / "top_k_precision.png",
    dpi=300
)

plt.close()


# ==========================================
# 5. FIGURE 3: ACTIVE LEARNING
# ==========================================

summary = (
    active
    .groupby(["strategy", "systems_acquired"])
    ["cumulative_positive_systems"]
    .agg(["mean", "std"])
    .reset_index()
)

plt.figure(figsize=(8, 5))

for strategy in summary["strategy"].unique():

    subset = summary[
        summary["strategy"] == strategy
    ]

    plt.errorbar(
        subset["systems_acquired"],
        subset["mean"],
        yerr=subset["std"],
        marker="o",
        capsize=4,
        label=strategy
    )

plt.xlabel("Planetary Systems Acquired")
plt.ylabel("Mean Cumulative Positive Systems")

plt.title("Active Learning: Random vs Uncertainty Sampling")

plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()

plt.savefig(
    FIG_DIR / "active_learning_comparison.png",
    dpi=300
)

plt.close()


# ==========================================
# 6. FIGURE 4: PAIRED IMPROVEMENT
# ==========================================

final_results = active[
    active["systems_acquired"] == 50
]

paired = final_results.pivot(
    index="simulation",
    columns="strategy",
    values="cumulative_positive_systems"
)

differences = (
    paired["Uncertainty"] - paired["Random"]
)

plt.figure(figsize=(8, 5))

plt.hist(
    differences,
    bins=10,
    edgecolor="black"
)

plt.axvline(
    differences.mean(),
    linestyle="--",
    label=f"Mean improvement = {differences.mean():.2f}"
)

plt.xlabel(
    "Additional Positive Systems Discovered by Uncertainty Sampling"
)

plt.ylabel("Number of Simulations")

plt.title("Paired Active-Learning Improvements")

plt.legend()

plt.tight_layout()

plt.savefig(
    FIG_DIR / "paired_improvements.png",
    dpi=300
)

plt.close()


# ==========================================
# 7. COMPLETION
# ==========================================

print("\nAll figures generated successfully.")

for file in FIG_DIR.iterdir():

    print(file)