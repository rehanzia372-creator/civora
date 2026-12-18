"""C10 Data access: the only module that talks to PostgreSQL.

Every query is parameterised. Functions that change more than one row do so
inside a single transaction.
"""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

DatabaseError = psycopg.Error
DuplicateError = psycopg.errors.UniqueViolation

COMPLAINT_SELECT = """
    SELECT c.complaint_id, c.student_id, c.assigned_to, c.category, c.location,
           c.description, c.status, c.priority, c.created_at, c.other_detail,
           CASE WHEN c.category = 'Other' THEN 'Other: ' || c.other_detail
                ELSE c.category END AS category_label,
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


def ref(complaint_id):
    """Return the public complaint number, for example CIV-000012."""
    return f"CIV-{complaint_id:06d}"


def _notify(connection, user_id, complaint_id, message):
    """Add one notification on an open transaction."""
    connection.execute(
        "INSERT INTO notifications (user_id, complaint_id, message) VALUES (%s, %s, %s)",
        (user_id, complaint_id, message[:200]),
    )


def _notify_admins(connection, complaint_id, message):
    """Add the same notification for every administrator on an open transaction."""
    connection.execute(
        "INSERT INTO notifications (user_id, complaint_id, message) "
        "SELECT user_id, %s, %s FROM users WHERE role = 'admin'",
        (complaint_id, message[:200]),
    )


def insert_complaint(student_id, category, location, description, other_detail=None):
    """Store a Pending complaint, its first history row and its notifications in one transaction."""
    with get_connection() as connection:
        complaint_id = connection.execute(
            "INSERT INTO complaints (student_id, category, other_detail, location, description) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING complaint_id",
            (student_id, category, other_detail, location, description),
        ).fetchone()["complaint_id"]
        _insert_history(connection, complaint_id, student_id, "Pending", "Complaint submitted")
        label = f"Other: {other_detail}" if category == "Other" else category
        _notify(connection, student_id, complaint_id,
                f"{ref(complaint_id)} was received. An administrator will review it, set a "
                "priority and assign a technician.")
        _notify_admins(connection, complaint_id, f"New complaint {ref(complaint_id)}: {label}, {location}.")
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
    row = connection.execute(
        "SELECT c.student_id, t.full_name FROM complaints c, users t "
        "WHERE c.complaint_id = %s AND t.user_id = %s", (complaint_id, technician_id)).fetchone()
    _notify(connection, technician_id, complaint_id, f"{ref(complaint_id)} was assigned to you.")
    _notify(connection, row["student_id"], complaint_id,
            f"{ref(complaint_id)} was assigned to {row['full_name']}.")


def save_status_change(connection, complaint_id, new_status, changed_by, comment):
    """Update the status and add the history row on the same transaction."""
    student_id = connection.execute(
        "UPDATE complaints SET status = %s WHERE complaint_id = %s RETURNING student_id",
        (new_status, complaint_id)).fetchone()["student_id"]
    _insert_history(connection, complaint_id, changed_by, new_status, comment)
    text = (f"{ref(complaint_id)} has been resolved." if new_status == "Resolved"
            else f"{ref(complaint_id)} is now {new_status}.")
    _notify(connection, student_id, complaint_id, text + (f" Note: {comment}" if comment else ""))


def count_by(column):
    """Return {value: number of complaints} for 'status' or 'priority'."""
    if column not in ("status", "priority"):
        raise ValueError("Unsupported column")
    with get_connection() as connection:
        rows = connection.execute(
            f"SELECT {column} AS value, COUNT(*) AS total FROM complaints GROUP BY {column}"
        ).fetchall()
    return {row["value"]: row["total"] for row in rows}


SCHEMA_FILE = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def ensure_schema():
    """Bring the database up to date by running database/schema.sql, which is safe to repeat."""
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(7042)")  # one starter at a time
        connection.execute(sql)


def insert_contact_message(user_id, name, email, topic, message):
    """Store one contact message and return its number."""
    with get_connection() as connection:
        number = connection.execute(
            "INSERT INTO contact_messages (user_id, name, email, topic, message) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING message_id",
            (user_id, name, email, topic, message),
        ).fetchone()["message_id"]
        _notify_admins(connection, None, f"New message ({topic}) from {name}.")
        return number


def count_recent_messages(email, minutes=60):
    """Return how many messages this email address sent in the last ``minutes``."""
    with get_connection() as connection:
        return connection.execute(
            "SELECT COUNT(*) AS total FROM contact_messages "
            "WHERE email = %s AND created_at > NOW() - make_interval(mins => %s)",
            (email, minutes),
        ).fetchone()["total"]


def fetch_contact_messages(status=None):
    """Return contact messages, newest first, optionally only Open or Closed ones."""
    where, values = ("WHERE status = %s", (status,)) if status else ("", ())
    with get_connection() as connection:
        return connection.execute(
            "SELECT message_id, user_id, name, email, topic, message, status, created_at "
            "FROM contact_messages " + where + " ORDER BY message_id DESC LIMIT 200", values
        ).fetchall()


def set_message_status(message_id, status):
    """Set a message to Open or Closed; return True if it exists."""
    with get_connection() as connection:
        return connection.execute(
            "UPDATE contact_messages SET status = %s WHERE message_id = %s RETURNING message_id",
            (status, message_id),
        ).fetchone() is not None


PROFILE_FIELDS = ("degree", "programme", "semester", "student_number", "phone")


def fetch_profile(user_id):
    """Return the saved profile fields and whether a photo exists (never the photo itself)."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT degree, programme, semester, student_number, phone, "
            "(photo IS NOT NULL) AS has_photo, updated_at FROM user_profiles WHERE user_id = %s",
            (user_id,)).fetchone()
    return row or {"degree": None, "programme": None, "semester": None, "student_number": None,
                   "phone": None, "has_photo": False, "updated_at": None}


def save_profile(user_id, full_name, fields, photo=None, photo_type=None, remove_photo=False):
    """Save the name and profile fields; replace or remove the photo when asked."""
    with get_connection() as connection:
        connection.execute("UPDATE users SET full_name = %s WHERE user_id = %s", (full_name, user_id))
        connection.execute("INSERT INTO user_profiles (user_id) VALUES (%s) ON CONFLICT DO NOTHING",
                           (user_id,))
        connection.execute(
            "UPDATE user_profiles SET degree = %s, programme = %s, semester = %s, "
            "student_number = %s, phone = %s, updated_at = NOW() WHERE user_id = %s",
            (*(fields[name] for name in PROFILE_FIELDS), user_id))
        if photo is not None:
            connection.execute("UPDATE user_profiles SET photo = %s, photo_type = %s WHERE user_id = %s",
                               (photo, photo_type, user_id))
        elif remove_photo:
            connection.execute("UPDATE user_profiles SET photo = NULL, photo_type = NULL "
                               "WHERE user_id = %s", (user_id,))


def delete_student(user_id):
    """Remove a student, their complaints, history, notices, messages and profile in one transaction."""
    with get_connection() as connection:
        connection.execute("DELETE FROM notifications WHERE user_id = %s OR complaint_id IN "
                           "(SELECT complaint_id FROM complaints WHERE student_id = %s)", (user_id, user_id))
        connection.execute("DELETE FROM status_history WHERE complaint_id IN "
                           "(SELECT complaint_id FROM complaints WHERE student_id = %s)", (user_id,))
        connection.execute("DELETE FROM complaints WHERE student_id = %s", (user_id,))
        connection.execute("DELETE FROM contact_messages WHERE user_id = %s", (user_id,))
        connection.execute("DELETE FROM users WHERE user_id = %s AND role = 'student'", (user_id,))


def fetch_photo(user_id):
    """Return (bytes, 'jpeg' or 'png') for this user's photo, or None."""
    with get_connection() as connection:
        row = connection.execute("SELECT photo, photo_type FROM user_profiles "
                                 "WHERE user_id = %s AND photo IS NOT NULL", (user_id,)).fetchone()
    return (bytes(row["photo"]), row["photo_type"]) if row else None


def fetch_notifications(user_id):
    """Return the 50 newest notifications for one user."""
    with get_connection() as connection:
        return connection.execute(
            "SELECT notification_id, complaint_id, message, is_read, created_at FROM notifications "
            "WHERE user_id = %s ORDER BY notification_id DESC LIMIT 50", (user_id,)).fetchall()


def count_unread(user_id):
    """Return how many notifications this user has not read."""
    with get_connection() as connection:
        return connection.execute("SELECT COUNT(*) AS total FROM notifications "
                                  "WHERE user_id = %s AND NOT is_read", (user_id,)).fetchone()["total"]


def mark_all_read(user_id):
    """Mark every notification of this user as read."""
    with get_connection() as connection:
        connection.execute("UPDATE notifications SET is_read = TRUE WHERE user_id = %s", (user_id,))
