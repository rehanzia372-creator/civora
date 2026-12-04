"""Unit U2 (C5 authentication)."""
import pytest
from flask import session

from app import auth, data
from app.errors import RuleError
from conftest import PASSWORD, make_user


def test_tc_a01_register_stores_salted_hash_only():
    """NFR01: two equal passwords give two different hashes."""
    first = auth.register_user("Ann", "Ann@Example.com", "Secret123", "Secret123")
    second = auth.register_user("Bob", "bob@example.com", "Secret123", "Secret123")
    a, b = data.fetch_user(user_id=first), data.fetch_user(user_id=second)
    assert a["email"] == "ann@example.com" and a["role"] == "student"
    assert a["password_hash"].startswith("$2") and "Secret123" not in a["password_hash"]
    assert a["password_hash"] != b["password_hash"]


def test_tc_a02_duplicate_and_invalid_registration_rejected():
    auth.register_user("Ann", "ann@example.com", "Secret123", "Secret123")
    with pytest.raises(RuleError, match="already exists"):
        auth.register_user("Ann", "ANN@example.com", "Secret123", "Secret123")
    with pytest.raises(RuleError):
        auth.register_user("", "x", "1", "2")


@pytest.mark.parametrize("email, password", [
    pytest.param("ann@example.com", "wrong-pass1", id="TC-A03-wrong-password"),
    pytest.param("nobody@example.com", PASSWORD, id="TC-A04-unknown-email"),
    pytest.param("", "", id="TC-A05-empty"),
])
def test_login_refused_with_one_message(email, password):
    make_user("student", "ann@example.com")
    with pytest.raises(RuleError, match="Email or password is incorrect"):
        auth.authenticate_user(email, password)


def test_tc_a06_correct_login_returns_user():
    make_user("student", "ann@example.com")
    assert auth.authenticate_user(" ANN@example.com ", PASSWORD)["email"] == "ann@example.com"


def test_tc_a07_five_failures_lock_then_expire(monkeypatch):
    make_user("student", "ann@example.com")
    clock = [1000.0]
    monkeypatch.setattr(auth.time, "monotonic", lambda: clock[0])
    for _ in range(auth.MAX_FAILURES):
        with pytest.raises(RuleError, match="incorrect"):
            auth.authenticate_user("ann@example.com", "bad-pass1")
    with pytest.raises(RuleError, match="Too many attempts"):
        auth.authenticate_user("ann@example.com", PASSWORD)
    clock[0] += auth.LOCK_SECONDS + 1
    assert auth.authenticate_user("ann@example.com", PASSWORD)


def test_tc_a08_failure_table_is_bounded():
    auth._failures.update({f"{n}@x.y": (1, 0.0) for n in range(10_001)})
    with pytest.raises(RuleError):
        auth.authenticate_user("new@example.com", "bad-pass1")
    assert len(auth._failures) == 1


def test_tc_a09_session_holds_only_the_user_id(app):
    user = make_user("student", "ann@example.com")
    with app.test_request_context():
        session["old"] = "value"
        auth.start_session(user)
        assert dict(session) == {"_permanent": True, "user_id": user["user_id"]}


def test_tc_a10_database_failure_means_signed_out(app, monkeypatch):
    def broken(**_kwargs):
        raise data.DatabaseError("down")
    monkeypatch.setattr(data, "fetch_user", broken)
    with app.test_request_context():
        session["user_id"] = 1
        assert auth.current_user() is None
