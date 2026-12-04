"""Civora technology trial: a minimal Flask application."""
from flask import Flask, jsonify

from app.data import check_connection


def create_app():
    app = Flask(__name__)

    @app.get("/health")
    def health():
        """Report whether the application can reach the database."""
        connected = check_connection()
        status_code = 200 if connected else 503
        return jsonify(application="Civora", database=connected), status_code

    return app
