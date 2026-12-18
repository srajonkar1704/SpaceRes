import numpy as np
import pandas as pd

from pathlib import Path

import joblib
import json
from datetime import datetime, timezone

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    brier_score_loss,
    precision_score,
    recall_score,
    f1_score
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR / "data" / "processed" / "matched_data.csv"
)

RESULTS_DIR = (
    BASE_DIR / "results" / "final_evaluation"
)

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. LOAD DATA
# ==========================================

data = pd.read_csv(DATA_PATH)

print("Dataset shape:", data.shape)


# ==========================================
# 3. DEFINE FEATURES
# ==========================================

tsm_features = [
    "calculated_tsm"
]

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

combined_features = (
    tsm_features + environmental_features
)


# Verify required columns

required_columns = (
    tsm_features
    + environmental_features
    + ["p_habitable", "hostname"]
)

missing_columns = [
    col for col in required_columns
    if col not in data.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# ==========================================
# 4. CREATE MODEL
# ==========================================

def create_model():

    return Pipeline([

        (
            "imputer",
            SimpleImputer(strategy="median")
        ),

        (
            "scaler",
            StandardScaler()
        ),

        (
            "classifier",
            LogisticRegression(
                max_iter=3000,
                class_weight="balanced",
                random_state=42
            )
        )

    ])


# ==========================================
# 5. RECREATE ORIGINAL DATA SPLIT
# ==========================================

y = data["p_habitable"]

groups = data["hostname"]

outer_cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

development_idx, test_idx = next(
    outer_cv.split(
        data,
        y,
        groups
    )
)

development_data = data.iloc[
    development_idx
].copy()

test_data = data.iloc[
    test_idx
].copy()


print("\nDevelopment dataset:", development_data.shape)
print("Test dataset:", test_data.shape)

print("\nTest target distribution:")
print(test_data["p_habitable"].value_counts())


# Verify no planetary system overlap

assert set(
    development_data["hostname"]
).isdisjoint(
    set(test_data["hostname"])
)

print("\nGroup separation verified.")


# ==========================================
# 6. PREPARE TRAINING AND TEST DATA
# ==========================================

y_train = development_data["p_habitable"]

y_test = test_data["p_habitable"]

X_train = {
    "TSM-only": development_data[tsm_features],

    "Environmental-only":
        development_data[environmental_features],

    "Combined":
        development_data[combined_features]
}

X_test = {
    "TSM-only": test_data[tsm_features],

    "Environmental-only":
        test_data[environmental_features],

    "Combined":
        test_data[combined_features]
}


# ==========================================
# 7. TRAIN AND EVALUATE MODELS
# ==========================================

models = {}

predictions = {}

evaluation_results = []


for model_name in X_train:

    print("\n" + "=" * 50)
    print("MODEL:", model_name)
    print("=" * 50)

    model = create_model()

    # Train exclusively on development data

    model.fit(
        X_train[model_name],
        y_train
    )

    # Predict on untouched test data

    probabilities = model.predict_proba(
        X_test[model_name]
    )[:, 1]

    predicted_labels = (
        probabilities >= 0.5
    ).astype(int)

    models[model_name] = model

    predictions[model_name] = probabilities

    # Calculate evaluation metrics

    ap = average_precision_score(
        y_test,
        probabilities
    )

    roc_auc = roc_auc_score(
        y_test,
        probabilities
    )

    brier = brier_score_loss(
        y_test,
        probabilities
    )

    precision = precision_score(
        y_test,
        predicted_labels,
        zero_division=0
    )

    recall = recall_score(
        y_test,
        predicted_labels,
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        predicted_labels,
        zero_division=0
    )

    result = {
        "Model": model_name,
        "Average Precision": ap,
        "ROC-AUC": roc_auc,
        "Brier Score": brier,
        "Precision": precision,
        "Recall": recall,
        "F1": f1
    }

    evaluation_results.append(result)

    print("Average Precision:", ap)
    print("ROC-AUC:", roc_auc)
    print("Brier Score:", brier)
    print("Precision:", precision)
    print("Recall:", recall)
    print("F1:", f1)


# ==========================================
# 8. TOP-K CANDIDATE EVALUATION
# ==========================================

top_k_results = []

for model_name, probabilities in predictions.items():

    sorted_indices = np.argsort(
        probabilities
    )[::-1]

    for k in [10, 20, 50, 100]:

        selected_indices = sorted_indices[:k]

        actual_positives = y_test.iloc[
            selected_indices
        ].sum()

        precision_at_k = (
            actual_positives / k
        )

        recall_at_k = (
            actual_positives / y_test.sum()
        )

        top_k_results.append({

            "Model": model_name,

            "K": k,

            "Positive Candidates": int(
                actual_positives
            ),

            "Precision@K": precision_at_k,

            "Recall@K": recall_at_k

        })


# ==========================================
# 9. ALL-NEGATIVE BRIER BASELINE
# ==========================================

baseline_brier = brier_score_loss(
    y_test,
    np.zeros(len(y_test))
)

print("\nAll-negative Brier baseline:", baseline_brier)


# ==========================================
# 10. SAVE RESULTS
# ==========================================

evaluation_df = pd.DataFrame(
    evaluation_results
)

top_k_df = pd.DataFrame(
    top_k_results
)

evaluation_df.to_csv(
    RESULTS_DIR / "test_evaluation_metrics.csv",
    index=False
)

top_k_df.to_csv(
    RESULTS_DIR / "test_top_k_results.csv",
    index=False
)


# Save test predictions

prediction_df = pd.DataFrame({

    "hostname": test_data["hostname"].values,

    "actual_label": y_test.values,

    "TSM_only_probability": predictions["TSM-only"],

    "Environmental_only_probability":
        predictions["Environmental-only"],

    "Combined_probability": predictions["Combined"]

})

prediction_df.to_csv(
    RESULTS_DIR / "test_predictions.csv",
    index=False
)


# ==========================================
# 11. DISPLAY FINAL RESULTS
# ==========================================

print("\n========== FINAL TEST METRICS ==========")

print(
    evaluation_df.round(4).to_string(index=False)
)

print("\n========== TOP-K RESULTS ==========")

print(
    top_k_df.round(4).to_string(index=False)
)

print("\nAll results saved to:")
print(RESULTS_DIR)

# ==========================================
# 11. SAVE FINAL MODEL ARTIFACTS
# ==========================================

MODEL_DIR = RESULTS_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

model_features = {
    "TSM-only": tsm_features,
    "Environmental-only": environmental_features,
    "Combined": combined_features
}

model_filenames = {
    "TSM-only": "tsm_only_model.joblib",
    "Environmental-only": "environmental_only_model.joblib",
    "Combined": "combined_model.joblib"
}

# Save each complete pipeline

for model_name, model in models.items():

    model_path = MODEL_DIR / model_filenames[model_name]

    joblib.dump(model, model_path)

    print(f"Saved {model_name}: {model_path}")


# ==========================================
# 12. SAVE MODEL METADATA
# ==========================================

metadata = {
    "project": "Exoplanet Candidate Prioritization",

    "research_objective": (
        "Evaluate whether environmental features "
        "improve prioritization beyond TSM."
    ),

    "target": {
        "column": "p_habitable",
        "meaning": (
            "PHL catalog-derived binary classification. "
            "Not independently verified habitability."
        ),
        "positive_class": 1
    },

    "models": {},

    "training": {
        "algorithm": "Logistic Regression",
        "max_iter": 3000,
        "class_weight": "balanced",
        "scaler": "StandardScaler",
        "imputation": "Median",
        "training_data": "Development dataset only",
        "split": "StratifiedGroupKFold",
        "random_state": 42
    },

    "evaluation": {
        "test_records": int(len(test_data)),
        "test_positive_records": int(y_test.sum()),
        "test_negative_records": int((y_test == 0).sum()),
        "threshold": 0.5
    },

    "probability_warning": (
        "Model outputs are raw classification scores expressed "
        "as probabilities for the PHL proxy label. They are not "
        "calibrated probabilities of actual habitability."
    ),

    "created_at_utc": datetime.now(
        timezone.utc
    ).isoformat()
}


for model_name in models:

    metadata["models"][model_name] = {
        "filename": model_filenames[model_name],
        "features": model_features[model_name],
        "number_of_features": len(
            model_features[model_name]
        )
    }


metadata_path = MODEL_DIR / "model_metadata.json"

with open(metadata_path, "w") as file:

    json.dump(
        metadata,
        file,
        indent=4
    )

print("\nModel metadata saved:", metadata_path)


# ==========================================
# 13. VERIFY SAVED MODELS
# ==========================================

print("\n========== MODEL VERIFICATION ==========")

for model_name, filename in model_filenames.items():

    model_path = MODEL_DIR / filename

    loaded_model = joblib.load(model_path)

    sample_features = test_data[
        model_features[model_name]
    ].head(5)

    sample_predictions = loaded_model.predict_proba(
        sample_features
    )[:, 1]

    print(f"\n{model_name}")

    print("Loaded successfully.")

    print("Sample probabilities:", sample_predictions)

print("\nAll models saved and verified successfully.")