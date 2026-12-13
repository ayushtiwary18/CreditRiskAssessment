
import pandas as pd

# Load dataset
def load_portfolio_data():

    data = pd.read_csv("data/credit_risk_dataset.csv")

    # Remove duplicate records
    data = data.drop_duplicates()

    return data


# Calculate portfolio KPIs
def calculate_portfolio_kpis(data):

    total_loans = len(data)

    defaulted_loans = (data["loan_status"] == 1).sum()

    non_defaulted_loans = (data["loan_status"] == 0).sum()

    default_rate = (defaulted_loans / total_loans) * 100

    average_loan_amount = data["loan_amnt"].mean()

    average_interest_rate = data["loan_int_rate"].mean()

    # Loan amount associated with defaulted records
    defaulted_loan_amount = data.loc[
        data["loan_status"] == 1,
        "loan_amnt"
    ].sum()

    total_loan_amount = data["loan_amnt"].sum()

    defaulted_principal_share = (
        defaulted_loan_amount / total_loan_amount
    ) * 100

    return {
        "total_loans": total_loans,
        "defaulted_loans": defaulted_loans,
        "non_defaulted_loans": non_defaulted_loans,
        "default_rate": round(default_rate, 2),
        "average_loan_amount": round(average_loan_amount, 2),
        "average_interest_rate": round(average_interest_rate, 2),
        "defaulted_loan_amount": defaulted_loan_amount,
        "defaulted_principal_share": round(
            defaulted_principal_share, 2
        )
    }


# 1. Loan Grade Analysis
def calculate_grade_analysis(data):

    result = data.groupby("loan_grade")["loan_status"].agg(
        total_applicants="count",
        actual_defaults="sum",
        default_rate="mean"
    ).reset_index()

    result["default_rate"] = result["default_rate"] * 100

    return result.sort_values("loan_grade")


# 2. Loan Purpose Analysis
def calculate_intent_analysis(data):

    result = data.groupby("loan_intent")["loan_status"].agg(
        total_applicants="count",
        actual_defaults="sum",
        default_rate="mean"
    ).reset_index()

    result["default_rate"] = result["default_rate"] * 100

    return result.sort_values("default_rate", ascending=False)


# 3. Income Risk Analysis
def calculate_income_risk_analysis(data):

    data = data.copy()

    data["income_segment"] = pd.cut(
        data["loan_percent_income"],
        bins=[0, 0.10, 0.20, 0.30, 0.40, float("inf")],
        labels=[
            "Very Low",
            "Low",
            "Moderate",
            "High",
            "Very High"
        ],
        include_lowest=True
    )

    result = data.groupby(
        "income_segment",
        observed=False
    )["loan_status"].agg(
        total_applicants="count",
        actual_defaults="sum",
        default_rate="mean"
    ).reset_index()

    result["default_rate"] = result["default_rate"] * 100

    return result


# 4. Home Ownership Analysis
def calculate_home_ownership_analysis(data):

    result = data.groupby(
        "person_home_ownership"
    )["loan_status"].agg(
        total_applicants="count",
        actual_defaults="sum",
        default_rate="mean"
    ).reset_index()

    result["default_rate"] = result["default_rate"] * 100

    return result.sort_values("default_rate", ascending=False)
