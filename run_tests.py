import sys, os, json, sqlite3, tempfile
from pathlib import Path
import pandas as pd

PROJ = Path(sys.argv[1])
sys.path.insert(0, str(PROJ))
import src.database as db

# isolate to a fresh temp db
tmp = Path(tempfile.mkdtemp()) / "t.db"
db.DATABASE_PATH = tmp
db.create_database()

results = []
def rec(tid, module, desc, expected, ok, observed):
    results.append(dict(id=tid, module=module, desc=desc, expected=expected,
                        observed=observed, status="Pass" if ok else "Fail"))

def expect_error(fn, *a, **k):
    try:
        fn(*a, **k); return None
    except ValueError as e:
        return str(e)

# --- Users ---
admin_id = db.create_user("admin01", "AdminPassword#2026", role="admin")
rec("TC-DB-01","database","Create first administrator account","User row created and ID returned",
    admin_id == 1, f"Returned user ID {admin_id}")
e = expect_error(db.create_user, "abc", "LongEnoughPass1")
rec("TC-DB-02","database","Reject username shorter than 4 characters","ValueError with message",
    e is not None, e)
e = expect_error(db.create_user, "lender01", "short")
rec("TC-DB-03","database","Reject password shorter than 12 characters","ValueError with message",
    e is not None, e)
e = expect_error(db.create_user, "lender01", "LongEnoughPass1", role="manager")
rec("TC-DB-04","database","Reject invalid role","ValueError with message", e is not None, e)
l1 = db.create_user("lender01", "LenderPassword#1")
l2 = db.create_user("lender02", "LenderPassword#1")
e = expect_error(db.create_user, "lender01", "AnotherPassword#9")
rec("TC-DB-05","database","Reject duplicate username","ValueError: Username already exists.",
    e == "Username already exists.", e)
con = sqlite3.connect(tmp)
rows = con.execute("SELECT username,password_hash,password_salt FROM users WHERE username IN ('lender01','lender02')").fetchall()
con.close()
plain_absent = all("LenderPassword#1" not in r[1] for r in rows)
rec("TC-DB-06","database","Same password for two users gives different salts and hashes",
    "Different salt and hash; no plain-text password stored",
    rows[0][1] != rows[1][1] and rows[0][2] != rows[1][2] and plain_absent,
    f"hash length {len(rows[0][1])} hex chars, salt length {len(rows[0][2])} hex chars, salts differ: {rows[0][2]!=rows[1][2]}")
u = db.authenticate_user("lender01", "LenderPassword#1")
rec("TC-AU-01","authentication","Login with correct credentials","Dictionary with id, username, role",
    u == {"id": l1, "username": "lender01", "role": "lender"}, str(u))
u = db.authenticate_user("  lender01  ", "LenderPassword#1")
rec("TC-AU-02","authentication","Username with surrounding spaces is trimmed","Login succeeds",
    u is not None, "Login succeeded" if u else "None")
u = db.authenticate_user("lender01", "WrongPassword#1")
rec("TC-AU-03","authentication","Login with wrong password","None returned", u is None, str(u))
u = db.authenticate_user("nobody", "WhateverPass#1")
rec("TC-AU-04","authentication","Login with unknown username","None returned", u is None, str(u))
db.set_lender_active(l2, False)
u = db.authenticate_user("lender02", "LenderPassword#1")
st = db.get_user_by_id(l2)
rec("TC-AU-05","authentication","Deactivated lender cannot log in","is_active = 0 and login returns None",
    u is None and st[3] == 0, f"is_active={st[3]}, login result={u}")
db.set_lender_active(admin_id, False)
st = db.get_user_by_id(admin_id)
rec("TC-AU-06","authentication","set_lender_active cannot deactivate an admin","Admin stays active",
    st[3] == 1, f"admin is_active={st[3]}")
db.set_lender_active(l2, True)
u = db.authenticate_user("lender02", "LenderPassword#1")
rec("TC-AU-07","authentication","Reactivated lender can log in again","Login succeeds",
    u is not None, "Login succeeded" if u else "None")

# --- Assessments ---
app_data = {"person_age": 28, "person_income": 60000, "person_home_ownership": "RENT",
            "person_emp_length": 3, "loan_intent": "PERSONAL", "loan_grade": "C",
            "loan_amnt": 10000, "loan_int_rate": 13.5, "loan_percent_income": 10000/60000,
            "cb_person_default_on_file": "N", "cb_person_cred_hist_length": 5}
res_ok = {"risk_score": 0.0369, "threshold": 0.16, "prediction": "Not Flagged as Potential Default Risk"}
res_bad = {"risk_score": 0.9909, "threshold": 0.16, "prediction": "Potential Default Risk"}
ids = [db.save_assessment(app_data, res_ok, user_id=l1) for _ in range(3)]
ids += [db.save_assessment(app_data, res_bad, user_id=l2) for _ in range(2)]
ids += [db.save_assessment(app_data, res_ok, user_id=None)]
rec("TC-DB-07","database","Save assessments and return database IDs","Sequential IDs returned",
    ids == [1,2,3,4,5,6], str(ids))
r1 = db.get_lender_assessments(l1); r2 = db.get_lender_assessments(l2)
rec("TC-DB-08","database","Lender history returns only that lender's records",
    "lender01: 3 records, lender02: 2 records", len(r1) == 3 and len(r2) == 2,
    f"lender01={len(r1)}, lender02={len(r2)}")
disp2 = sorted(r[0] for r in r2)
rec("TC-DB-09","database","Per-lender assessment numbers start at 1","lender02 numbers are 1, 2 (database IDs 4, 5)",
    disp2 == [1, 2] and sorted(r[1] for r in r2) == [4, 5],
    f"display numbers {disp2}, database IDs {sorted(r[1] for r in r2)}")
g = db.get_admin_assessment_groups()
rec("TC-DB-10","database","Admin view groups records by lender, legacy last",
    "Groups lender01, lender02, Legacy / Unassigned", list(g.keys()) == ["lender01","lender02","Legacy / Unassigned"],
    str({k: len(v) for k, v in g.items()}))
cols = 18
rec("TC-DB-11","database","History rows match the 18 columns used by the app","18 values per row",
    all(len(r) == cols for r in r1), f"{len(r1[0])} values per row")
e = expect_error(db.get_all_assessments)
rec("TC-DB-12","database","get_all_assessments() without a user ID (as called in test_database.py)",
    "ValueError, because a lender ID is required", e is not None, e)
a = db.get_all_assessments(is_admin=True)
rec("TC-DB-13","database","get_all_assessments(is_admin=True) returns every record","6 records", len(a) == 6, f"{len(a)} records")
con = sqlite3.connect(tmp)
fk = con.execute("PRAGMA foreign_key_list(assessments)").fetchall()
con.close()
rec("TC-DB-14","database","assessments.user_id references users.id","Foreign key present",
    any(f[2] == "users" for f in fk), str([(f[2], f[3], f[4]) for f in fk]))

# --- PDF ---
from src.report_generator import generate_assessment_pdf
ASSESSMENT_COLUMNS = ["Assessment No.","ID","Created At","Age","Income","Home Ownership","Employment Length",
    "Loan Intent","Loan Grade","Loan Amount","Interest Rate","Loan-to-Income Ratio","Previous Default",
    "Credit History Length","Risk Score","Threshold","Prediction","Model Version"]
df = pd.DataFrame(r1, columns=ASSESSMENT_COLUMNS)
pdf = generate_assessment_pdf(df.iloc[0])
out = Path(sys.argv[2]); out.write_bytes(pdf)
rec("TC-PDF-01","report_generator","Generate PDF for a saved assessment","Valid PDF bytes (starts with %PDF)",
    pdf[:4] == b"%PDF", f"{len(pdf):,} bytes, header {pdf[:5]!r}")
legacy_cols = ASSESSMENT_COLUMNS[1:]
try:
    a_df = pd.DataFrame(db.get_all_assessments(is_admin=True), columns=legacy_cols)
    generate_assessment_pdf(a_df.iloc[0]); ok = True; msg = "PDF generated"
except Exception as ex:
    ok = False; msg = type(ex).__name__
rec("TC-PDF-02","report_generator","PDF from get_all_assessments rows using test_report.py column list",
    "PDF generated", ok, msg)

# --- Bulk validation (logic copied from app.py) ---
ALLOWED_HOME = ["RENT","MORTGAGE","OWN","OTHER"]
ALLOWED_INTENT = ["PERSONAL","EDUCATION","MEDICAL","VENTURE","HOMEIMPROVEMENT","DEBTCONSOLIDATION"]
ALLOWED_GRADE = list("ABCDEFG"); ALLOWED_DEFAULT = ["N","Y"]
NUMERIC = ["person_age","person_income","person_emp_length","loan_amnt","loan_int_rate","cb_person_cred_hist_length"]
REQUIRED = ["person_age","person_income","person_home_ownership","person_emp_length","loan_intent","loan_grade",
            "loan_amnt","loan_int_rate","cb_person_default_on_file","cb_person_cred_hist_length"]
def validate(row):
    errs = []; a = dict(row)
    for c in NUMERIC:
        try:
            a[c] = float(a[c])
            if pd.isna(a[c]): raise ValueError
        except (TypeError, ValueError):
            errs.append(f"{c} must be numeric")
    if not errs:
        age = a["person_age"]
        if age < 18 or age > 100 or age % 1 != 0: errs.append("Age must be a whole number between 18 and 100")
        if a["person_income"] <= 0: errs.append("Income must be greater than zero")
        emp = a["person_emp_length"]
        if emp < 0 or emp % 1 != 0: errs.append("Employment length must be a non-negative whole number")
        if emp > age - 18: errs.append("Employment length exceeds age minus 18")
        h = a["cb_person_cred_hist_length"]
        if h < 0 or h % 1 != 0: errs.append("Credit history must be a non-negative whole number")
        if h > age - 18: errs.append("Credit history exceeds age minus 18")
        if a["loan_amnt"] <= 0: errs.append("Loan amount must be greater than zero")
        if a["loan_int_rate"] < 0 or a["loan_int_rate"] > 100: errs.append("Interest rate must be between 0 and 100")
    for c in ["person_home_ownership","loan_intent","loan_grade","cb_person_default_on_file"]:
        a[c] = str(a[c]).strip().upper()
    if a["person_home_ownership"] not in ALLOWED_HOME: errs.append("Invalid home ownership value")
    if a["loan_intent"] not in ALLOWED_INTENT: errs.append("Invalid loan intent")
    if a["loan_grade"] not in ALLOWED_GRADE: errs.append("Loan grade must be A through G")
    if a["cb_person_default_on_file"] not in ALLOWED_DEFAULT: errs.append("Previous default must be N or Y")
    return errs
base = {"person_age":28,"person_income":60000,"person_home_ownership":"RENT","person_emp_length":3,
        "loan_intent":"PERSONAL","loan_grade":"C","loan_amnt":10000,"loan_int_rate":13.5,
        "cb_person_default_on_file":"N","cb_person_cred_hist_length":5}
cases = [
 ("TC-BV-01","Valid template row",{}, "No errors"),
 ("TC-BV-02","Lower-case categories with spaces",{"person_home_ownership":" rent ","loan_grade":"c"}, "No errors (normalised)"),
 ("TC-BV-03","Age below 18",{"person_age":17}, "Age error"),
 ("TC-BV-04","Non-numeric income",{"person_income":"sixty"}, "person_income must be numeric"),
 ("TC-BV-05","Employment longer than age minus 18",{"person_age":22,"person_emp_length":6}, "Employment length exceeds age minus 18"),
 ("TC-BV-06","Interest rate above 100",{"loan_int_rate":120}, "Interest rate error"),
 ("TC-BV-07","Invalid loan grade",{"loan_grade":"H"}, "Loan grade must be A through G"),
 ("TC-BV-08","Missing interest rate (blank cell)",{"loan_int_rate":float("nan")}, "loan_int_rate must be numeric"),
 ("TC-BV-09","Invalid loan intent",{"loan_intent":"WEDDING"}, "Invalid loan intent"),
 ("TC-BV-10","Fractional age",{"person_age":30.5}, "Age error"),
]
for tid, d, ch, exp in cases:
    row = dict(base); row.update(ch); errs = validate(row)
    ok = (len(errs) == 0) if exp.startswith("No errors") else len(errs) > 0
    rec(tid,"bulk validation",d,exp,ok,"; ".join(errs) if errs else "Row marked Valid")

# --- Dashboard functions ---
import src.dashboard as dash
syn = pd.DataFrame({
 "loan_status":[1,0,0,1,0,0,1,0],
 "loan_amnt":[1000,2000,3000,4000,5000,6000,7000,8000],
 "loan_int_rate":[10,12,None,14,9,11,15,8],
 "loan_grade":list("AABBCCDD"),
 "loan_intent":["PERSONAL","MEDICAL"]*4,
 "person_home_ownership":["RENT","OWN","MORTGAGE","RENT"]*2,
 "loan_percent_income":[0.0,0.05,0.15,0.25,0.35,0.45,0.10,0.20]})
k = dash.calculate_portfolio_kpis(syn)
rec("TC-DS-01","dashboard","Portfolio KPIs on an 8-row sample (3 defaults)","Default rate 37.5%, defaulted principal share 33.33%",
    k["default_rate"] == 37.5 and k["defaulted_principal_share"] == 33.33,
    f"default_rate={k['default_rate']}, share={k['defaulted_principal_share']}, avg rate={k['average_interest_rate']}")
gr = dash.calculate_grade_analysis(syn)
rec("TC-DS-02","dashboard","Grade analysis counts and rates","Grade A 50%, B 50%, C 0%, D 50%",
    list(gr["default_rate"].round(1)) == [50.0, 50.0, 0.0, 50.0], str(list(gr["default_rate"].round(1))))
inc = dash.calculate_income_risk_analysis(syn)
rec("TC-DS-03","dashboard","Loan-to-income segmentation keeps a ratio of 0 in 'Very Low'","Very Low count includes the 0.0 row (3 rows)",
    int(inc.loc[inc["income_segment"]=="Very Low","total_applicants"].iloc[0]) == 3,
    str(dict(zip(inc["income_segment"].astype(str), inc["total_applicants"]))))
ho = dash.calculate_home_ownership_analysis(syn)
rec("TC-DS-04","dashboard","Home ownership analysis sorted by default rate","Rates in descending order",
    list(ho["default_rate"]) == sorted(ho["default_rate"], reverse=True),
    ", ".join(f"{a} {b:.1f}%" for a, b in zip(ho["person_home_ownership"], ho["default_rate"])))

json.dump(results, open(sys.argv[3], "w"), indent=1)
for r in results:
    print(r["id"], r["status"], "|", r["observed"])
print(sum(r["status"]=="Pass" for r in results), "/", len(results))
