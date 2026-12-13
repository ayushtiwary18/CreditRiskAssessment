import joblib
import pandas as pd
import shap

from pathlib import Path
from scipy import sparse


# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = PROJECT_DIR / "models" / "best_xgb_pipeline.joblib"
DATA_PATH = PROJECT_DIR / "data" / "credit_risk_dataset.csv"


# Load fitted pipeline
model_pipeline = joblib.load(MODEL_PATH)

preprocessor = model_pipeline.named_steps["preprocessor"]
xgb_model = model_pipeline.named_steps["model"]


# Cache the SHAP explainer after its first initialization
explainer = None


def get_explainer():

    global explainer

    if explainer is not None:
        return explainer

    # Load reference data
    background_data = pd.read_csv(DATA_PATH)

    # Remove target column
    background_data = background_data.drop(
        columns=["loan_status"],
        errors="ignore"
    )

    # Use a small reference sample
    background_data = background_data.sample(
        n=min(100, len(background_data)),
        random_state=42
    )

    # Transform using the fitted preprocessor
    background_transformed = preprocessor.transform(
        background_data
    )

    if sparse.issparse(background_transformed):
        background_transformed = background_transformed.toarray()

    # Create SHAP explainer
    explainer = shap.TreeExplainer(
        xgb_model,
        data=background_transformed,
        feature_perturbation="interventional"
    )

    return explainer


def explain_credit_risk(applicant_data):

    # Convert applicant data into DataFrame
    applicant_df = pd.DataFrame([applicant_data])

    # Transform applicant using fitted preprocessor
    applicant_transformed = preprocessor.transform(
        applicant_df
    )

    if sparse.issparse(applicant_transformed):
        applicant_transformed = applicant_transformed.toarray()

    # Calculate SHAP values
    shap_explainer = get_explainer()

    shap_values = shap_explainer(
        applicant_transformed
    )

    # Extract values for the applicant
    values = shap_values.values[0]

    # Get transformed feature names
    feature_names = preprocessor.get_feature_names_out()

    # Group contributions by original feature
    grouped_contributions = {}

    for name, value in zip(feature_names, values):

        if name.startswith("num__"):
            original_name = name.replace("num__", "")

        elif name.startswith("cat__"):
            encoded_name = name.replace("cat__", "")

            # Identify original categorical feature
            original_name = next(
                (
                    feature
                    for feature in applicant_data
                    if encoded_name.startswith(feature + "_")
                ),
                encoded_name
            )

        else:
            original_name = name

        grouped_contributions[original_name] = (
            grouped_contributions.get(original_name, 0)
            + float(value)
        )

    # Convert grouped contributions into a list
    contributions = []

    for name, value in grouped_contributions.items():

        readable_name = name.replace("_", " ").title()

        contributions.append({
            "feature": readable_name,
            "shap_value": value
        })

    # Sort by absolute contribution
    contributions.sort(
        key=lambda item: abs(item["shap_value"]),
        reverse=True
    )

    return contributions[:5]