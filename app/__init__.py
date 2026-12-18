"""Civora: University Facilities and Complaint Management System."""
import hmac
import mimetypes
import os
import secrets
from datetime import timedelta

from flask import Flask, abort, render_template, request, session

from app import auth, data, notices
from app.routes import bp

# Some Windows computers report .css and .js as plain text. Because Civora also
# sends "nosniff", the browser would then ignore the styles and scripts.
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("text/javascript", ".js")

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


def csrf_token():
    """Return the CSRF token for this session, creating it when needed."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def create_app(config=None):
    """Build and configure the Flask application.

    :param config: optional settings that override the defaults (used by tests).
    :raises RuntimeError: if no secret key is set in production.
    """
    app = Flask(__name__)
    production = os.environ.get("CIVORA_ENV", "production") == "production"
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=64 * 1024,
        CSRF_ENABLED=True,
    )
    app.config.update(config or {})
    if not app.config["SECRET_KEY"]:
        if production and not app.config.get("TESTING"):
            raise RuntimeError("SECRET_KEY must be set.")
        app.config["SECRET_KEY"] = secrets.token_hex(32)

    app.register_blueprint(bp)

    if production and not app.config.get("TESTING"):
        try:
            data.ensure_schema()
        except data.DatabaseError:
            pass  # pages then report the database as unavailable until it is reachable

    @app.before_request
    def allow_profile_photo():
        """The profile form may carry a photo, so it gets a larger limit than other forms."""
        if request.path == "/profile" and request.method == "POST":
            request.max_content_length = 400 * 1024

    @app.before_request
    def protect_forms():
        """Reject any POST request without the matching CSRF token."""
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            sent = request.form.get("csrf_token", "")
            if not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
                abort(400, "Your form expired. Please go back, reload the page and try again.")

    @app.after_request
    def add_security_headers(response):
        """Attach the security headers to every response."""
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
        if production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    # A global (not a context processor) so that imported macros can use it too.
    app.add_template_global(csrf_token)
    def page_context():
        """Give every page the signed-in user and their unread notification count."""
        user = auth.current_user()
        try:
            unread = notices.unread_count(user) if user else 0
        except data.DatabaseError:
            unread = 0
        return {"current_user": user, "unread_count": unread}

    app.context_processor(page_context)
    app.add_template_filter(lambda number: f"CIV-{number:06d}", "ref")
    app.add_template_filter(lambda moment: moment.strftime("%d %b %Y, %H:%M UTC"), "when")

    def error_page(code, message):
        """Render the shared error page."""
        return render_template("error.html", code=code, message=message), code

    app.register_error_handler(400, lambda e: error_page(400, e.description))
    app.register_error_handler(403, lambda e: error_page(403, "You do not have access to this page."))
    app.register_error_handler(404, lambda e: error_page(404, "We could not find that page."))
    app.register_error_handler(413, lambda e: error_page(413, "That request is too large."))
    app.register_error_handler(
        data.DatabaseError,
        lambda e: error_page(503, "The database is unavailable. Please try again shortly."),
    )
    return app
