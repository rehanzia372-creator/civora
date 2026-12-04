# Civora

University Facilities and Complaint Management System (M35376 coursework).

This repository currently holds a **technology trial only**, not the finished application.
The trial checks that:

1. Flask can reach PostgreSQL (`/health`).
2. `database/schema.sql` creates the three planned tables.
3. A database constraint rejects an unknown role.
4. Complaint validation handles boundary values.

The tests run automatically on GitHub Actions against a temporary PostgreSQL 16 database.
