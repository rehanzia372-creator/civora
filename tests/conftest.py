"""Shared fixtures. Needs DATABASE_URL pointing at an empty TEST database."""
import os
import re
from pathlib import Path

import bcrypt
import pytest

from app import auth, create_app, data

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
PASSWORD = "Passw0rd!"
HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(4)).decode()


def pytest_sessionstart(session):
    """Refuse to run without a database whose name ends in _test."""
    url = os.environ.get("DATABASE_URL", "")
    if not url.split("?")[0].endswith("_test"):
        pytest.exit("Set DATABASE_URL to a database whose name ends in _test.", returncode=2)


@pytest.fixture(autouse=True)
def database(monkeypatch):
    """Give every test empty tables and fast password hashing."""
    monkeypatch.setattr(auth, "HASH_ROUNDS", 4)
    auth._failures.clear()
    with data.get_connection() as connection:
        connection.execute("DROP TABLE IF EXISTS notifications, user_profiles, contact_messages, status_history, complaints, users")
        connection.execute(SCHEMA)


def make_user(role, email, name=None):
    """Insert a user with the shared test password and return its row."""
    user_id = data.insert_user(name or f"Test {role}", email, HASH, role)
    return data.fetch_user(user_id=user_id)


@pytest.fixture
def users():
    """Two students, one administrator and two technicians."""
    return {
        "student": make_user("student", "student@example.com"),
        "student2": make_user("student", "student2@example.com"),
        "admin": make_user("admin", "admin@example.com"),
        "tech": make_user("technician", "tech@example.com", "Tech A"),
        "tech2": make_user("technician", "tech2@example.com", "Tech B"),
    }


@pytest.fixture
def app():
    """The application in test mode, with CSRF switched on."""
    return create_app({"TESTING": True, "SECRET_KEY": "test-only", "SESSION_COOKIE_SECURE": False})


class Browser:
    """A small helper that fills in CSRF tokens like a real browser."""

    def __init__(self, app):
        self.client = app.test_client()

    def get(self, path, **kwargs):
        return self.client.get(path, **kwargs)

    def token(self):
        self.client.get("/")
        page = self.client.get("/login", follow_redirects=True).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)

    def post(self, path, data=None, **kwargs):
        return self.client.post(path, data={**(data or {}), "csrf_token": self.token()}, **kwargs)

    def login(self, email, password=PASSWORD):
        return self.post("/login", {"email": email, "password": password})


@pytest.fixture
def browser(app):
    """Factory: browser() is anonymous, browser('email') is logged in."""
    def make(email=None):
        client = Browser(app)
        if email:
            assert client.login(email).status_code == 302
        return client
    return make


def new_complaint(student, location="Room 1", description="Projector is broken",
                  category="Classroom equipment"):
    """Create a complaint through the service and return its number."""
    from app import complaints
    return complaints.create_complaint(student, category, location, description)
