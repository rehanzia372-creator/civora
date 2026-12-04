from pathlib import Path

import psycopg
import pytest

from app import create_app
from app.data import get_connection
from app.validation import validate_complaint

SCHEMA = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def test_health_reaches_database():
    response = create_app().test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["database"] is True


def test_schema_creates_three_tables():
    with get_connection() as connection:
        connection.execute(SCHEMA.read_text())
        rows = connection.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public'"
        ).fetchall()
    assert {"users", "complaints", "status_history"} <= {row[0] for row in rows}


def test_database_rejects_unknown_role():
    with get_connection() as connection:
        connection.execute(SCHEMA.read_text())
        with pytest.raises(psycopg.errors.CheckViolation):
            connection.execute(
                "INSERT INTO users (full_name, email, password_hash, role) "
                "VALUES ('Test', 'test@example.com', 'x', 'visitor')"
            )
        connection.rollback()


@pytest.mark.parametrize(
    "location, description, valid",
    [
        ("Room 1", "x", True),
        ("Room 1", "x" * 1000, True),
        ("Room 1", "x" * 1001, False),
        ("", "Projector is broken", False),
    ],
)
def test_validate_complaint_boundaries(location, description, valid):
    errors = validate_complaint("Classroom equipment", location, description)
    assert (errors == []) is valid
