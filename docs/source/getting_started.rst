Getting started
===============

You need Python 3.12 or later and a PostgreSQL database.

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements-dev.txt

Create the tables by running ``database/schema.sql``, then set the two staff
passwords in ``database/staff_accounts.sql`` and run it. Do not commit real
passwords.

.. code-block:: bash

   export DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE
   python run_local.py

Open http://127.0.0.1:5000.

Configuration
-------------

.. list-table::
   :header-rows: 1

   * - Variable
     - Meaning
   * - ``DATABASE_URL``
     - PostgreSQL connection string
   * - ``SECRET_KEY``
     - Signs the session cookie; required in production
   * - ``CIVORA_ENV``
     - ``production`` (default) or ``development``
