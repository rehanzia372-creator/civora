# Civora

[![CI](https://github.com/rehanzia372-creator/civora/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rehanzia372-creator/civora/actions/workflows/ci.yml) ![Tests](https://img.shields.io/badge/tests-134%20passed-brightgreen) ![Coverage](https://img.shields.io/badge/coverage-99%25-brightgreen)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![HTML5](https://img.shields.io/badge/HTML5-markup-E34F26?logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/CSS3-styles-1572B6?logo=css&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-ES6-323330?logo=javascript&logoColor=white) ![SQL](https://img.shields.io/badge/SQL-PostgreSQL-4169E1?logo=postgresql&logoColor=white)

![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white) ![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3.9-7952B3?logo=bootstrap&logoColor=white) ![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?logo=supabase&logoColor=white) ![Gunicorn](https://img.shields.io/badge/Gunicorn-499848?logo=gunicorn&logoColor=white) ![Render](https://img.shields.io/badge/Render-000000?logo=render&logoColor=white) ![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?logo=pytest&logoColor=white) ![Playwright](https://img.shields.io/badge/Playwright-2EAD33) ![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?logo=githubactions&logoColor=white) ![Sphinx](https://img.shields.io/badge/Sphinx-000000?logo=sphinx&logoColor=white) ![Read the Docs](https://img.shields.io/badge/Read%20the%20Docs-8CA1AF?logo=readthedocs&logoColor=white)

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
| Student | Register, log in, report a problem, follow its status and comments |
| Facilities administrator | Search and filter, set priority, assign a technician, view the dashboard |
| Maintenance technician | See assigned jobs and move them to In Progress and Resolved |

## Architecture

A three-tier web application: browser pages, a Flask application and a PostgreSQL database.

<p align="center"><img src="docs/images/architecture.png" alt="Three-tier architecture diagram" width="700"></p>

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
