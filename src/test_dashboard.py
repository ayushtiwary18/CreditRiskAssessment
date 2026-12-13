from dashboard import (
    load_portfolio_data,
    calculate_portfolio_kpis,
    calculate_grade_analysis,
    calculate_intent_analysis,
    calculate_income_risk_analysis,
    calculate_home_ownership_analysis
)

data = load_portfolio_data()

print("\n--- LOAN GRADE ANALYSIS ---")
print(calculate_grade_analysis(data).round(2).to_string(index=False))

print("\n--- LOAN PURPOSE ANALYSIS ---")
print(calculate_intent_analysis(data).round(2).to_string(index=False))

print("\n--- INCOME RISK ANALYSIS ---")
print(calculate_income_risk_analysis(data).round(2).to_string(index=False))

print("\n--- HOME OWNERSHIP ANALYSIS ---")
print(calculate_home_ownership_analysis(data).round(2).to_string(index=False))