"""Run Civora on your own computer (development only)."""
import os

os.environ.setdefault("CIVORA_ENV", "development")

from app import create_app  # noqa: E402

if __name__ == "__main__":
    create_app().run(port=5000)
