from prediction import predict_credit_risk

sample_applicant = {
    "person_age": 28,
    "person_income": 60000,
    "person_home_ownership": "RENT",
    "person_emp_length": 3,
    "loan_intent": "PERSONAL",
    "loan_grade": "C",
    "loan_amnt": 10000,
    "loan_int_rate": 13.5,
    "loan_percent_income": 10000 / 60000,
    "cb_person_default_on_file": "N",
    "cb_person_cred_hist_length": 5
}

result = predict_credit_risk(sample_applicant)

print(result)