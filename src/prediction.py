import joblib
import json
import pandas as pd

# Load trained model
model = joblib.load("models/best_xgb_pipeline.joblib")

# Load model metadata
with open("models/model_metadata.json", "r") as file:
    metadata = json.load(file)

THRESHOLD = metadata["classification_threshold"]


def predict_credit_risk(applicant_data):

    applicant_df = pd.DataFrame([applicant_data])

    risk_score = model.predict_proba(applicant_df)[0][1]

    if risk_score >= THRESHOLD:
        prediction = "Potential Default Risk"
    else:
        prediction = "Not Flagged as Potential Default Risk"

    return {
        "risk_score": round(float(risk_score), 4),
        "threshold": THRESHOLD,
        "prediction": prediction
    }