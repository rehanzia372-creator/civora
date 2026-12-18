Architecture
============

Civora is a closed three-tier application. Pages (C1 to C3) are served by one
Flask application, which alone connects to PostgreSQL.

.. image:: ../images/architecture-v2.png
   :alt: Three-tier architecture generated from the code

.. list-table::
   :header-rows: 1

   * - Component
     - Code
   * - C1 to C3 web pages
     - ``app/templates``, ``app/static``
   * - C4 routes
     - ``app/routes.py``
   * - C5 authentication
     - ``app/auth.py``
   * - C6 complaint service
     - ``app/complaints.py``
   * - C7 assignment and status
     - ``app/workflow.py``
   * - C8 dashboard service
     - ``app/dashboard.py``
   * - C9 validation
     - ``app/validation.py``
   * - C10 data access
     - ``app/data.py``
   * - C11 to C13 tables
     - ``database/schema.sql``
   * - C14 support service
     - ``app/support.py``
   * - C15 profile service
     - ``app/profile.py``
   * - C16 notifications
     - ``app/notices.py``
   * - C17 to C19 tables
     - ``database/schema.sql``

Security
--------

Passwords are stored as bcrypt hashes. Every protected route checks the login
and role; services check ownership and assignment. Queries are parameterised,
forms carry a CSRF token, responses carry a Content Security Policy, and Row
Level Security blocks Supabase's public web API from the tables.
