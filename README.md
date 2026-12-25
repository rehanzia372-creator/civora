# Civora

University facilities and complaint management system.
Coursework for M35376 Software Engineering Theory and Practice, University of Portsmouth.
Author: Muhammad Rehan (UP2601150).

- Live website: https://civora-c14u.onrender.com
- Documentation: [INSERT READ THE DOCS LINK HERE]
- Demo video: [INSERT DEMO VIDEO LINK HERE]

## What it does

Students report facility problems and follow them. Facilities administrators search,
prioritise and assign them and see totals. Maintenance technicians update the jobs
assigned to them. Every status change is recorded with user, date and comment.

## Screenshots

Taken from a local run with made-up data.

| Home | Log in (dark theme) |
|---|---|
| <img src="docs/images/home.png" alt="Home page" width="100%"> | <img src="docs/images/login.png" alt="Log in page in the dark theme" width="100%"> |

| Create account | Report a problem |
|---|---|
| <img src="docs/images/register.png" alt="Student registration form" width="100%"> | <img src="docs/images/submit.png" alt="Complaint form" width="100%"> |

| Administrator: all complaints | Administrator: dashboard |
|---|---|
| <img src="docs/images/admin.png" alt="Search and filter list of complaints" width="100%"> | <img src="docs/images/dashboard.png" alt="Dashboard with totals by status and priority" width="100%"> |

| Technician: assigned jobs | Complaint timeline |
|---|---|
| <img src="docs/images/jobs.png" alt="Jobs assigned to a technician" width="100%"> | <img src="docs/images/detail.png" alt="Complaint detail with status timeline" width="100%"> |

<p align="center"><img src="docs/images/phone.png" alt="My complaints on a phone-width screen" width="260"></p>

## Features by role

| Role | Can do |
|---|---|
| Student | Register, log in, report a problem (including an Other category with its own text), follow its status and comments, get notifications, keep a profile with a photo and a completion score, delete their own account |
| Facilities administrator | Search and filter, set priority, assign a technician, view the dashboard, read messages sent through the contact page |
| Maintenance technician | See assigned jobs and move them to In Progress and Resolved |

## Architecture

A three-tier web application: browser pages, a Flask application and a PostgreSQL database.
An arrow means "uses". Click the picture to see it full size.

<p align="center"><img src="docs/images/architecture_bw.png" alt="Civora three-tier architecture diagram" width="100%"></p>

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

Open `preview/index.html` by double-clicking. The folder is not stored in the repository;
build it with the command below, or use the copy in the project ZIP. The files in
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
