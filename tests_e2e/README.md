# Database Compatibility Test Results

This document records the Django unit-test and E2E suites run against SQLite
and the production database family, MySQL 8.0. The Docker Compose service uses
the `mysql:8.0` image tag; the server resolved to MySQL 8.0.46 for the run below.

## Environment

| Component | Version |
|---|---:|
| Python | 3.14.0 |
| Django | 6.0.6 |
| pytest | 9.1.1 |
| pytest-django | 4.12.0 |
| SQLite | 3.50.4 |
| MySQL server | 8.0.46 |
| Redis server | 7.4.10 |

Production currently uses MySQL 8.0. The exact MySQL server version was read
from the test database connection using Django's `connection.get_server_info()`.
The Compose image is tagged `mysql:8.0`, so the resolved patch version can
change as the upstream tag advances; record the actual version for each new
compatibility run.

## Test commands

The supported unit-test command is Django's test runner. The E2E suite is run
with pytest. Pytest uses `config.settings_test`, which replaces Django's cache
with `LocMemCache`; the configured database backend is retained.

### SQLite

In PowerShell, override the project `.env` setting for this process:

```powershell
$env:USE_MYSQL = "False"
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pytest tests_e2e/tests/
Remove-Item Env:\USE_MYSQL
```

### MySQL 8.0

The project-root `.env` must use `USE_MYSQL=True`, `MYSQL_HOST=127.0.0.1`, and
`MYSQL_PORT=3310`. Start MySQL and Redis, then run each suite sequentially:

```powershell
docker compose up -d db redis
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; connection.ensure_connection(); print(connection.connection.get_server_info())"
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pytest tests_e2e/tests/
docker compose down
```

The E2E suite uses pytest-django's local `live_server`; a separate Compose `web`
container is not required for these host-run commands. Redis is started for
the E2E environment. Run the suites one at a time: Django creates and destroys
a temporary `test_<MYSQL_NAME>` database, so concurrent runs can conflict.
The development database and its seeded data are not used as the test database.

## Results

| Database | Unit command | E2E command | Result |
|---|---|---|---|
| SQLite 3.50.4 | `manage.py test` | `pytest tests_e2e/tests/` | 157 passed; 140 passed |
| MySQL 8.0.46 | `manage.py test` | `pytest tests_e2e/tests/` | 157 passed; 140 passed |

No database-specific failures were found in these runs. The unit suite took
119.63 seconds on SQLite and 151.17 seconds on MySQL. The E2E suite took 125.44
seconds on SQLite and 730.50 seconds on MySQL.

## Database-sensitive behavior to keep covered

SQLite and MySQL can differ in:

- Case sensitivity, collation, and uniqueness for values such as email,
  slugs, and codes.
- Unique constraints involving soft-deleted rows.
- Transaction behavior in E2E tests, particularly when the live server runs
  in a separate thread.
- Ordering of rows when a query does not specify `ORDER BY`.
- Decimal precision and rounding in price calculations.

The current suites pass on both databases, but this does not remove the need
for explicit ordering, database-independent expectations, and regression tests
for these behaviors.

## Test discovery note

`pytest apps` is not a supported unit-test command with the current
`pytest.ini`: application unit tests are named `apps/*/tests.py`, while pytest
is configured for `test_*.py` files and the `tests_e2e/tests` path. Use
`python manage.py test` for Django unit tests. Unifying test discovery is
tracked separately in issue #189.
