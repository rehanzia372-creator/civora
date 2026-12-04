"""Save a copy of every page that opens by double-click, with styling.

The files in app/templates are templates: a browser cannot style them directly.
This writes finished pages with sample data to preview/. Forms do not work there.
It empties the database, so it only accepts one whose name ends in _test.
Run from the project root: python scripts/make_preview.py
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import complaints, create_app, data, workflow  # noqa: E402

PASSWORD_HASH = "$2b$04$" + "." * 53  # never used to log in


def sample_data():
    """Create invented users and complaints and return the users."""
    with data.get_connection() as connection:
        connection.execute("DROP TABLE IF EXISTS status_history, complaints, users")
        connection.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    users = {}
    for key, name, role in (("student", "Demo Student", "student"),
                            ("admin", "Facilities Admin", "admin"),
                            ("tech", "Taylor Technician", "technician")):
        number = data.insert_user(name, f"{key}@example.com", PASSWORD_HASH, role)
        users[key] = data.fetch_user(user_id=number)
    for row in (("IT and Wi-Fi", "Library, floor 2", "Wi-Fi disconnects every few minutes."),
                ("Classroom equipment", "Room 2.01", "Projector does not switch on."),
                ("Furniture", "Study room B", "Two chairs have broken backs.")):
        complaints.create_complaint(users["student"], *row)
    technician = str(users["tech"]["user_id"])
    workflow.prioritise_and_assign(users["admin"], 1, "High", technician)
    workflow.prioritise_and_assign(users["admin"], 2, "Medium", technician)
    workflow.update_status(users["tech"], 2, "In Progress", "Spare lamp collected.")
    return users


PAGES = {
    "home": (None, "/"), "login": (None, "/login"), "register": (None, "/register"),
    "student_new_complaint": ("student", "/complaints/new"),
    "student_my_complaints": ("student", "/complaints"),
    "student_timeline": ("student", "/complaints/2"),
    "admin_all_complaints": ("admin", "/admin/complaints"),
    "admin_assign": ("admin", "/admin/complaints/3/assign"),
    "admin_dashboard": ("admin", "/admin/dashboard"),
    "technician_jobs": ("tech", "/technician/complaints"),
    "technician_update_status": ("tech", "/complaints/2/status"),
}


def main():
    """Write the preview pages."""
    if not os.environ.get("DATABASE_URL", "").split("?")[0].endswith("_test"):
        sys.exit("Set DATABASE_URL to a database whose name ends in _test.")
    users = sample_data()
    app = create_app({"TESTING": True, "SECRET_KEY": "preview-only", "SESSION_COOKIE_SECURE": False})
    target = ROOT / "preview"
    target.mkdir(exist_ok=True)
    paths = {path: name for name, (_, path) in PAGES.items()}
    for name, (who, path) in PAGES.items():
        client = app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user_id"] = users[who]["user_id"]
        html = client.get(path).get_data(as_text=True)
        html = html.replace('="/static/', '="../app/static/')
        # Point links at the saved pages and switch the forms off.
        html = re.sub(r'href="(/[^"?]*)(\?[^"]*)?"',
                      lambda m: f'href="{paths[m[1]]}.html"' if m[1] in paths else 'href="#"', html)
        html = re.sub(r'<form method="(post|get)"( action="[^"]*")?', '<form onsubmit="return false"', html)
        html = re.sub(r'<input type="hidden" name="csrf_token"[^>]*>', "", html)
        (target / f"{name}.html").write_text(html, encoding="utf-8")
    items = "".join(f'<li><a href="{name}.html">{name.replace("_", " ")}</a></li>' for name in PAGES)
    (target / "index.html").write_text(
        '<!doctype html><html lang="en" data-bs-theme="light"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Civora preview</title>'
        '<link rel="stylesheet" href="../app/static/vendor/bootstrap.min.css">'
        '<link rel="stylesheet" href="../app/static/css/app.css">'
        '<body><main class="container py-4"><h1>Civora page preview</h1>'
        '<p>Sample data. These pages show the design only; run the application to use it.</p>'
        f'<div class="card3d"><ul>{items}</ul></div></main>', encoding="utf-8")
    print(f"{len(PAGES) + 1} pages written to {target}")


if __name__ == "__main__":
    main()
