"""Unit U6 (C10 data access and C11 to C13 tables)."""
import psycopg
import pytest

from app import dashboard, data
from conftest import HASH, SCHEMA, make_user


def run(sql, values=()):
    with data.get_connection() as connection:
        return connection.execute(sql, values).fetchall()


def test_tc_db01_schema_can_run_twice_and_enables_rls():
    with data.get_connection() as connection:
        connection.execute(SCHEMA)
    rows = run("SELECT relname FROM pg_class WHERE relrowsecurity ORDER BY relname")
    assert [r["relname"] for r in rows] == ["complaints", "contact_messages", "notifications", "status_history",
                                           "user_profiles", "users"]


@pytest.mark.parametrize("sql", [
    pytest.param("INSERT INTO users (full_name, email, password_hash, role) VALUES ('Ab','a@b.c','x','visitor')", id="TC-DB02-role"),
    pytest.param("INSERT INTO users (full_name, email, password_hash) VALUES ('Ab','A@b.c','x')", id="TC-DB03-uppercase-email"),
    pytest.param("INSERT INTO complaints (student_id, category, location, description) VALUES (1,'Other','a','b')", id="TC-DB04-category"),
    pytest.param("INSERT INTO complaints (student_id, category, location, description) VALUES (1,'Furniture','  ','b')", id="TC-DB05-blank-location"),
    pytest.param("INSERT INTO complaints (student_id, category, location, description, priority) VALUES (1,'Furniture','a','b','Urgent')", id="TC-DB06-priority"),
])
def test_constraints(sql):
    make_user("student", "s@example.com")
    with pytest.raises(psycopg.errors.CheckViolation), data.get_connection() as connection:
        connection.execute(sql)


def test_tc_db07_unique_email():
    make_user("student", "s@example.com")
    with pytest.raises(data.DuplicateError):
        data.insert_user("Two", "s@example.com", HASH)


def test_tc_db08_foreign_key():
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        data.insert_complaint(999, "Furniture", "a", "b")


def test_tc_db09_count_by_refuses_other_columns():
    with pytest.raises(ValueError):
        data.count_by("password_hash")


def test_tc_db10_missing_or_unreachable_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL")
    assert dashboard.is_healthy() is False
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@127.0.0.1:1/none_test")
    assert data.check_connection() is False


def test_tc_db11_staff_script(users):
    """The Supabase staff script refuses placeholders and its hashes work."""
    from pathlib import Path
    from app import auth
    script = (Path(__file__).parent.parent / "database" / "staff_accounts.sql").read_text(encoding="utf-8")
    with pytest.raises(psycopg.errors.RaiseException), data.get_connection() as connection:
        connection.execute(script)
    short = script.replace("'CHANGE_ME_ADMIN_1'", "'ab1'").replace("'CHANGE_ME_TECH_1'", "'Tech-pass-123'")
    with pytest.raises(psycopg.errors.RaiseException), data.get_connection() as connection:
        connection.execute(short)
    ready = script.replace("'CHANGE_ME_ADMIN_1'", "'Admin-pass-123'").replace("'CHANGE_ME_TECH_1'", "'Tech-pass-123'")
    with data.get_connection() as connection:
        connection.execute(ready)
    assert auth.authenticate_user("admin@civora.example", "Admin-pass-123")["role"] == "admin"
    assert auth.authenticate_user("tech2@civora.example", "Tech-pass-123")["role"] == "technician"
