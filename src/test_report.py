from src.database import get_all_assessments
from src.report_generator import generate_assessment_pdf

assessments = get_all_assessments()

if not assessments:
    print("No assessments found in database.")

else:
    columns = [
        "ID",
        "Created At",
        "Age",
        "Income",
        "Home Ownership",
        "Employment Length",
        "Loan Intent",
        "Loan Grade",
        "Loan Amount",
        "Interest Rate",
        "Loan-to-Income Ratio",
        "Previous Default",
        "Credit History Length",
        "Risk Score",
        "Threshold",
        "Prediction",
        "Model Version"
    ]

    import pandas as pd

    df = pd.DataFrame(assessments, columns=columns)

    record = df.iloc[0]

    pdf_data = generate_assessment_pdf(record)

    with open("test_assessment.pdf", "wb") as file:
        file.write(pdf_data)

    print("PDF generated successfully!")