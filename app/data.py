"""Data tier: the only module that talks to PostgreSQL."""
import os

import psycopg


def get_connection():
    """Open a connection using the DATABASE_URL environment variable."""
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5)


def check_connection():
    """Return True if a simple query succeeds, otherwise False."""
    try:
        with get_connection() as connection:
            return connection.execute("SELECT 1").fetchone()[0] == 1
    except (KeyError, psycopg.Error):
        return False
