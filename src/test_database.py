from src.database import create_database, get_all_assessments

create_database()

assessments = get_all_assessments()

print("Total assessments:", len(assessments))

for assessment in assessments:
    print(assessment)