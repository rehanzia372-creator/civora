# Civora

University facilities and complaint management system.
Coursework for M35376 Software Engineering Theory and Practice, University of Portsmouth.
Author: Muhammad Rehan (UP2601150).

- Live website: [INSERT LIVE WEBSITE LINK HERE]
- Documentation: [INSERT READ THE DOCS LINK HERE]
- Demo video: [INSERT DEMO VIDEO LINK HERE]

## What it does

Students report facility problems and follow them. Facilities administrators search,
prioritise and assign them and see totals. Maintenance technicians update the jobs
assigned to them. Every status change is recorded with user, date and comment.

## Stack

HTML, CSS, JavaScript and Bootstrap 5; Python and Flask; PostgreSQL (Supabase);
Gunicorn on Render; Pytest and Playwright; GitHub Actions; Sphinx on Read the Docs.

## Layout

| Path | Contents |
|---|---|
| `app/` | Flask application: routes, services, validation, data access, pages |
| `database/` | `schema.sql` and `staff_accounts.sql` for Supabase |
| `tests/` | Unit, integration, security, architecture and browser tests |
| `docs/` | Test plan, test report and Sphinx sources |
| `.github/` | Continuous integration and issue templates |

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE
python run_local.py
```

Run `database/schema.sql` on the database first. For staff accounts, replace the two
placeholder passwords in `database/staff_accounts.sql` in your SQL editor and run it.
Never commit real passwords.

## Look at the pages without running anything

Open `preview/index.html` by double-clicking (it comes with the ZIP). The files in
`app/templates/` are Flask templates, so opening one of those directly shows no
styling. To rebuild the preview: `python scripts/make_preview.py` with a `_test` database.

## Test it

Use a separate database whose name ends in `_test`; the tests delete its tables.

```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/civora_test
python -m playwright install chromium
python -m pytest --cov --cov-report=term-missing
```

See `docs/TEST_PLAN.md` and `docs/evidence/`.

## Third-party code

Bootstrap 5.3.9 (MIT licence) is stored in `app/static/vendor/`.
