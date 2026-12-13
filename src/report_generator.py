from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from io import BytesIO


def generate_assessment_pdf(record):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = styles["Title"]
    heading_style = styles["Heading2"]
    normal_style = styles["Normal"]

    story = []

    # Title
    story.append(
        Paragraph("Credit Risk Assessment Report", title_style)
    )

    story.append(Spacer(1, 15))

    # Assessment information
    story.append(
        Paragraph("Assessment Information", heading_style)
    )

    assessment_data = [
        ["Assessment ID", str(int(record["ID"]))],
        ["Assessment Date", str(record["Created At"])],
        ["Model Version", str(record["Model Version"])]
    ]

    assessment_table = Table(
        assessment_data,
        colWidths=[150, 350]
    )

    assessment_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(assessment_table)
    story.append(Spacer(1, 15))

    # Applicant information
    story.append(
        Paragraph("Applicant Information", heading_style)
    )

    applicant_data = [
        ["Age", str(record["Age"])],
        ["Annual Income", f"${record['Income']:,.2f}"],
        ["Home Ownership", str(record["Home Ownership"])],
        ["Employment Length", f"{record['Employment Length']} years"]
    ]

    applicant_table = Table(
        applicant_data,
        colWidths=[150, 350]
    )

    applicant_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(applicant_table)
    story.append(Spacer(1, 15))

    # Loan information
    story.append(
        Paragraph("Loan Information", heading_style)
    )

    loan_data = [
        ["Loan Intent", str(record["Loan Intent"])],
        ["Loan Grade", str(record["Loan Grade"])],
        ["Loan Amount", f"${record['Loan Amount']:,.2f}"],
        ["Interest Rate", f"{record['Interest Rate']}%"],
        ["Loan-to-Income Ratio", f"{record['Loan-to-Income Ratio']:.4f}"],
        ["Previous Default", str(record["Previous Default"])],
        ["Credit History Length", f"{record['Credit History Length']} years"]
    ]

    loan_table = Table(
        loan_data,
        colWidths=[150, 350]
    )

    loan_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(loan_table)
    story.append(Spacer(1, 15))

    # Model assessment
    story.append(
        Paragraph("Model Assessment", heading_style)
    )

    risk_data = [
        ["Risk Score", str(record["Risk Score"])],
        ["Classification Threshold", str(record["Threshold"])],
        ["Classification", str(record["Prediction"])]
    ]

    risk_table = Table(
        risk_data,
        colWidths=[150, 350]
    )

    risk_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    story.append(risk_table)
    story.append(Spacer(1, 20))

    # Disclaimer
    disclaimer = (
        "Disclaimer: This report contains an assessment generated "
        "by a machine learning model developed for an academic project. "
        "The risk score is not a calibrated probability of default. "
        "The model classification is not a lending decision and should "
        "not be used as the sole basis for approving or rejecting a loan."
    )

    story.append(
        Paragraph(disclaimer, normal_style)
    )

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()
