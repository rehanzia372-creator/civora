"""C10 Data access: the only module that talks to PostgreSQL.

Every query is parameterised. Functions that change more than one row do so
inside a single transaction.
"""
import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

DatabaseError = psycopg.Error
DuplicateError = psycopg.errors.UniqueViolation

COMPLAINT_SELECT = """
    SELECT c.complaint_id, c.student_id, c.assigned_to, c.category, c.location,
           c.description, c.status, c.priority, c.created_at,
           s.full_name AS student_name, t.full_name AS technician_name
      FROM complaints c
      JOIN users s ON s.user_id = c.student_id
      LEFT JOIN users t ON t.user_id = c.assigned_to
"""


@contextmanager
def get_connection():
    """Open a connection; commit on success and roll back on any error."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise psycopg.OperationalError("DATABASE_URL is not set")
    # prepare_threshold=None keeps the app compatible with connection poolers.
    with psycopg.connect(url, connect_timeout=10, row_factory=dict_row,
                         prepare_threshold=None) as connection:
        yield connection


def check_connection():
    """Return True if a simple query succeeds, otherwise False."""
    try:
        with get_connection() as connection:
            return connection.execute("SELECT 1 AS ok").fetchone()["ok"] == 1
    except psycopg.Error:
        return False


def insert_user(full_name, email, password_hash, role="student"):
    """Store a new user and return the new user_id."""
    with get_connection() as connection:
        return connection.execute(
            "INSERT INTO users (full_name, email, password_hash, role) "
            "VALUES (%s, %s, %s, %s) RETURNING user_id",
            (full_name, email, password_hash, role),
        ).fetchone()["user_id"]


def fetch_user(*, user_id=None, email=None):
    """Return one user by id or by email, or None."""
    column, value = ("user_id", user_id) if user_id is not None else ("email", email)
    with get_connection() as connection:
        return connection.execute(
            f"SELECT * FROM users WHERE {column} = %s", (value,)  # column is fixed above
        ).fetchone()


def fetch_technicians():
    """Return all technician accounts, ordered by name."""
    with get_connection() as connection:
        return connection.execute(
            "SELECT user_id, full_name FROM users WHERE role = 'technician' ORDER BY full_name"
        ).fetchall()


def insert_complaint(student_id, category, location, description):
    """Store a Pending complaint and its first history row in one transaction."""
    with get_connection() as connection:
        complaint_id = connection.execute(
            "INSERT INTO complaints (student_id, category, location, description) "
            "VALUES (%s, %s, %s, %s) RETURNING complaint_id",
            (student_id, category, location, description),
        ).fetchone()["complaint_id"]
        _insert_history(connection, complaint_id, student_id, "Pending", "Complaint submitted")
    return complaint_id


def _insert_history(connection, complaint_id, changed_by, new_status, comment):
    """Add one status_history row on an open transaction."""
    connection.execute(
        "INSERT INTO status_history (complaint_id, changed_by, new_status, staff_comment) "
        "VALUES (%s, %s, %s, %s)",
        (complaint_id, changed_by, new_status, comment or None),
    )


def fetch_complaints(*, complaint_id=None, student_id=None, assigned_to=None,
                     keyword=None, category=None, status=None, priority=None):
    """Return complaints matching every filter that is given, newest first."""
    clauses, values = [], []
    for column, value in (("c.complaint_id", complaint_id), ("c.student_id", student_id),
                          ("c.assigned_to", assigned_to), ("c.category", category),
                          ("c.status", status), ("c.priority", priority)):
        if value is not None:
            clauses.append(f"{column} = %s")
            values.append(value)
    if keyword:
        pattern = "%" + keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        clauses.append("(c.location ILIKE %s OR c.description ILIKE %s)")
        values += [pattern, pattern]
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with get_connection() as connection:
        return connection.execute(
            COMPLAINT_SELECT + where + " ORDER BY c.complaint_id DESC LIMIT 200", values
        ).fetchall()


def fetch_history(complaint_id):
    """Return the status history of one complaint, oldest first."""
    with get_connection() as connection:
        return connection.execute(
            "SELECT h.new_status, h.staff_comment, h.changed_at, u.full_name, u.role "
            "FROM status_history h JOIN users u ON u.user_id = h.changed_by "
            "WHERE h.complaint_id = %s ORDER BY h.history_id",
            (complaint_id,),
        ).fetchall()


def lock_complaint(connection, complaint_id):
    """Read one complaint and lock its row until the transaction ends."""
    return connection.execute(
        "SELECT * FROM complaints WHERE complaint_id = %s FOR UPDATE", (complaint_id,)
    ).fetchone()


def save_priority(connection, complaint_id, priority):
    """Update the priority on an open transaction."""
    connection.execute("UPDATE complaints SET priority = %s WHERE complaint_id = %s",
                       (priority, complaint_id))


def save_assignment(connection, complaint_id, technician_id):
    """Update the assigned technician on an open transaction."""
    connection.execute("UPDATE complaints SET assigned_to = %s WHERE complaint_id = %s",
                       (technician_id, complaint_id))


def save_status_change(connection, complaint_id, new_status, changed_by, comment):
    """Update the status and add the history row on the same transaction."""
    connection.execute("UPDATE complaints SET status = %s WHERE complaint_id = %s",
                       (new_status, complaint_id))
    _insert_history(connection, complaint_id, changed_by, new_status, comment)


def count_by(column):
    """Return {value: number of complaints} for 'status' or 'priority'."""
    if column not in ("status", "priority"):
        raise ValueError("Unsupported column")
    with get_connection() as connection:
        rows = connection.execute(
            f"SELECT {column} AS value, COUNT(*) AS total FROM complaints GROUP BY {column}"
        ).fetchall()
    return {row["value"]: row["total"] for row in rows}
