
import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_DIR / "database" / "credit_risk.db"

HASH_ITERATIONS = 310000


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_database():

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            person_age INTEGER,
            person_income REAL,
            person_home_ownership TEXT,
            person_emp_length REAL,
            loan_intent TEXT,
            loan_grade TEXT,
            loan_amnt REAL,
            loan_int_rate REAL,
            loan_percent_income REAL,
            cb_person_default_on_file TEXT,
            cb_person_cred_hist_length REAL,
            risk_score REAL,
            threshold REAL,
            prediction TEXT,
            model_version TEXT
        )
    """)

    columns = [
        row[1] for row in
        connection.execute(
            "PRAGMA table_info(assessments)"
        ).fetchall()
    ]

    if "user_id" not in columns:
        connection.execute("""
            ALTER TABLE assessments
            ADD COLUMN user_id INTEGER REFERENCES users(id)
        """)

    # Indexes improve lender-specific history queries.
    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_assessments_user_id
        ON assessments(user_id)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_assessments_created_at
        ON assessments(created_at)
    """)

    connection.commit()
    connection.close()


# --------------------------------------------------
# PASSWORD MANAGEMENT
# --------------------------------------------------

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return password_hash.hex(), salt.hex()


# --------------------------------------------------
# USER MANAGEMENT
# --------------------------------------------------

def create_user(username, password, role="lender"):

    username = username.strip()

    if len(username) < 4:
        raise ValueError(
            "Username must contain at least 4 characters."
        )

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    if role not in ["admin", "lender"]:
        raise ValueError("Invalid account role.")

    password_hash, password_salt = hash_password(password)

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO users (
                username,
                password_hash,
                password_salt,
                role
            )
            VALUES (?, ?, ?, ?)
        """, (
            username,
            password_hash,
            password_salt,
            role
        ))

        user_id = cursor.lastrowid

        connection.commit()
        return user_id

    except sqlite3.IntegrityError:
        connection.rollback()
        raise ValueError("Username already exists.")

    finally:
        connection.close()


def get_user_count():

    connection = get_connection()

    count = connection.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    connection.close()

    return count


def get_user_by_id(user_id):

    connection = get_connection()

    user = connection.execute("""
        SELECT id, username, role, is_active
        FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    connection.close()

    return user


def authenticate_user(username, password):

    connection = get_connection()

    user = connection.execute("""
        SELECT id, username, password_hash,
               password_salt, role, is_active
        FROM users
        WHERE username = ?
    """, (username.strip(),)).fetchone()

    connection.close()

    if user is None:
        return None

    user_id, username, stored_hash, stored_salt, role, active = user

    if not active:
        return None

    calculated_hash, _ = hash_password(
        password,
        bytes.fromhex(stored_salt)
    )

    if not hmac.compare_digest(calculated_hash, stored_hash):
        return None

    return {
        "id": user_id,
        "username": username,
        "role": role
    }


def get_all_users():

    connection = get_connection()

    users = connection.execute("""
        SELECT id, username, role, is_active, created_at
        FROM users
        ORDER BY id
    """).fetchall()

    connection.close()

    return users


def set_lender_active(user_id, is_active):

    connection = get_connection()

    connection.execute("""
        UPDATE users
        SET is_active = ?
        WHERE id = ? AND role = 'lender'
    """, (1 if is_active else 0, user_id))

    connection.commit()
    connection.close()


# --------------------------------------------------
# SAVE ASSESSMENT
# --------------------------------------------------

def save_assessment(
    applicant_data,
    result,
    user_id,
    model_version="XGBoost v1"
):

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO assessments (
                person_age,
                person_income,
                person_home_ownership,
                person_emp_length,
                loan_intent,
                loan_grade,
                loan_amnt,
                loan_int_rate,
                loan_percent_income,
                cb_person_default_on_file,
                cb_person_cred_hist_length,
                risk_score,
                threshold,
                prediction,
                model_version,
                user_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            applicant_data["person_age"],
            applicant_data["person_income"],
            applicant_data["person_home_ownership"],
            applicant_data["person_emp_length"],
            applicant_data["loan_intent"],
            applicant_data["loan_grade"],
            applicant_data["loan_amnt"],
            applicant_data["loan_int_rate"],
            applicant_data["loan_percent_income"],
            applicant_data["cb_person_default_on_file"],
            applicant_data["cb_person_cred_hist_length"],
            result["risk_score"],
            result["threshold"],
            result["prediction"],
            model_version,
            user_id
        ))

        assessment_id = cursor.lastrowid

        connection.commit()

        return assessment_id

    finally:
        connection.close()


# --------------------------------------------------
# COMMON ASSESSMENT COLUMNS
# --------------------------------------------------

ASSESSMENT_COLUMNS = """
    a.id,
    a.created_at,
    a.person_age,
    a.person_income,
    a.person_home_ownership,
    a.person_emp_length,
    a.loan_intent,
    a.loan_grade,
    a.loan_amnt,
    a.loan_int_rate,
    a.loan_percent_income,
    a.cb_person_default_on_file,
    a.cb_person_cred_hist_length,
    a.risk_score,
    a.threshold,
    a.prediction,
    a.model_version
"""


# --------------------------------------------------
# ORIGINAL ASSESSMENT HISTORY FUNCTION
# Kept for compatibility with existing code.
# --------------------------------------------------

def get_all_assessments(
    user_id=None,
    is_admin=False,
    include_username=False
):

    if not is_admin and user_id is None:
        raise ValueError("A lender user ID is required.")

    connection = get_connection()

    query = f"""
        SELECT
            {ASSESSMENT_COLUMNS}
    """

    if include_username:
        query += """,
            COALESCE(u.username, 'Legacy / Unassigned')
        """

    query += """
        FROM assessments a
    """

    if include_username:
        query += """
            LEFT JOIN users u ON a.user_id = u.id
        """

    parameters = ()

    if not is_admin:
        query += " WHERE a.user_id = ?"
        parameters = (user_id,)

    query += " ORDER BY a.created_at DESC, a.id DESC"

    data = connection.execute(
        query,
        parameters
    ).fetchall()

    connection.close()

    return data


# --------------------------------------------------
# LENDER-SPECIFIC ASSESSMENT HISTORY
# --------------------------------------------------

def get_lender_assessments(user_id):

    connection = get_connection()

    query = f"""
        SELECT
            ROW_NUMBER() OVER (
                ORDER BY a.created_at ASC, a.id ASC
            ) AS display_id,

            {ASSESSMENT_COLUMNS}

        FROM assessments a

        WHERE a.user_id = ?

        ORDER BY a.created_at DESC, a.id DESC
    """

    data = connection.execute(
        query,
        (user_id,)
    ).fetchall()

    connection.close()

    return data


# --------------------------------------------------
# ADMIN: LENDER-WISE ASSESSMENT HISTORY
# --------------------------------------------------

def get_admin_assessment_groups():

    connection = get_connection()

    query = f"""
        SELECT
            COALESCE(
                u.username,
                'Legacy / Unassigned'
            ) AS lender_name,

            ROW_NUMBER() OVER (
                PARTITION BY a.user_id
                ORDER BY a.created_at ASC, a.id ASC
            ) AS display_id,

            {ASSESSMENT_COLUMNS}

        FROM assessments a

        LEFT JOIN users u
            ON a.user_id = u.id

        ORDER BY
            CASE WHEN a.user_id IS NULL THEN 1 ELSE 0 END,
            lender_name,
            a.created_at DESC,
            a.id DESC
    """

    records = connection.execute(query).fetchall()

    connection.close()

    grouped_records = {}

    for record in records:

        lender_name = record[0]

        if lender_name not in grouped_records:
            grouped_records[lender_name] = []

        # Remove lender_name from the row.
        # Keep display ID and internal database ID.
        grouped_records[lender_name].append(record[1:])

    return grouped_records


# --------------------------------------------------
# DELETE EXISTING ASSESSMENTS
# Keeps all users and login accounts.
# Call manually only after taking a database backup.
# --------------------------------------------------

def clear_all_assessments():

    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM assessments"
        )

        deleted_count = cursor.rowcount

        # Restart global database ID numbering.
        connection.execute("""
            DELETE FROM sqlite_sequence
            WHERE name = 'assessments'
        """)

        connection.commit()

        return deleted_count

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

create_database()
