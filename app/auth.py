"""C5 Authentication: accounts, password hashing, sessions and role checks."""
import time
from functools import wraps

import bcrypt
from flask import abort, flash, g, redirect, session, url_for

from app import data
from app.errors import RuleError
from app.validation import validate_registration

HASH_ROUNDS = 12
MAX_FAILURES = 5
LOCK_SECONDS = 300
_failures = {}
# Compared when an email is unknown, so both paths take a similar time.
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt(HASH_ROUNDS))


def register_user(full_name, email, password, confirm):
    """Create a student account and return its user_id.

    Public registration can only create students.

    :raises RuleError: if the details are invalid or the email is already used.
    """
    errors = validate_registration(full_name, email, password, confirm)
    if errors:
        raise RuleError(*errors)
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(HASH_ROUNDS)).decode()
    try:
        return data.insert_user(full_name.strip(), email.strip().lower(), password_hash, "student")
    except data.DuplicateError as error:
        raise RuleError("An account with that email already exists.") from error


def authenticate_user(email, password):
    """Return the user for a correct email and password.

    Five wrong attempts for one email block further attempts for five minutes.

    :raises RuleError: with a message that does not reveal which part was wrong.
    """
    email = (email or "").strip().lower()
    count, since = _failures.get(email, (0, 0.0))
    if count >= MAX_FAILURES and time.monotonic() - since < LOCK_SECONDS:
        raise RuleError("Too many attempts. Please wait five minutes and try again.")
    if count >= MAX_FAILURES:
        count = 0
    user = data.fetch_user(email=email) if email and "\x00" not in email else None
    secret = (password or "").encode()[:72]
    stored = user["password_hash"].encode() if user else _DUMMY_HASH
    if bcrypt.checkpw(secret, stored) and user:
        _failures.pop(email, None)
        return user
    if len(_failures) > 10_000:
        _failures.clear()
    _failures[email] = (count + 1, time.monotonic())
    raise RuleError("Email or password is incorrect.")


def delete_account(user, password, confirmed):
    """Delete a student's own account after the password and a tick box confirm it.

    :raises RuleError: if the user is not a student, the box is not ticked or the password is wrong.
    """
    if user["role"] != "student":
        raise RuleError("Only student accounts can be deleted here.")
    if not confirmed:
        raise RuleError("Tick the box to confirm that you want to delete your account.")
    if not bcrypt.checkpw((password or "").encode()[:72], user["password_hash"].encode()):
        raise RuleError("The password is incorrect.")
    data.delete_student(user["user_id"])


def start_session(user):
    """Begin a fresh signed session for the user."""
    session.clear()
    session.permanent = True
    session["user_id"] = user["user_id"]


def current_user():
    """Return the signed-in user, read from the database once per request."""
    if "user" not in g:
        user_id = session.get("user_id")
        try:
            g.user = data.fetch_user(user_id=user_id) if user_id else None
        except data.DatabaseError:
            g.user = None
    return g.user


def require_role(*roles):
    """Decorator: allow only signed-in users who have one of ``roles``."""
    def decorate(view):
        """Wrap one view with the check."""
        @wraps(view)
        def guarded(*args, **kwargs):
            """Run the view only for an allowed user."""
            user = current_user()
            if user is None:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("main.login"))
            if user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return guarded
    return decorate
