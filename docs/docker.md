# Docker Development and Test Runbook

This guide is the end-to-end runbook for running LodgixHub with Docker Compose,
including MySQL initialization, migrations, fake data, tests, and shutdown.
For Redis-specific details, see [redis.md](./redis.md). For Celery worker and
Beat operations, see [celery.md](./celery.md).

## Prerequisites

- Docker Desktop with Docker Compose.
- Ports `7000` (Django), `3310` (MySQL), and `6379` (Redis) available on localhost.
- A host directory for persistent MySQL data. On Windows, use an absolute path
  on the desired drive, for example `D:/DB/LodgixHub`.

## Configure environment files

Create the host and container environment files from the example:

```powershell
Copy-Item .env.example .env
Copy-Item .env.example .env.docker
```

The project-root `.env` is read by Compose for variable interpolation and by
host-run Django commands. Configure:

- `MYSQL_HOST=127.0.0.1` and `MYSQL_PORT=3310` for host-run commands.
- `MYSQL_NAME`, `MYSQL_USER`, and `MYSQL_PASSWORD` for the application database
  and user. Use matching values in `.env.docker`.
- `DB_ROOT_PASSWORD` for the MySQL root account. Keep it different from
  `MYSQL_PASSWORD`. Compose reads this from the project-root `.env`; it does not
  interpolate values from the service `env_file`.
- `MYSQL_DATA_DIR` as the absolute directory where MySQL should persist its
  files, for example `D:/DB/LodgixHub`.

In `.env.docker`, set the same application database name and credentials, plus
`MYSQL_HOST=db` and `MYSQL_PORT=3306`. Set `FAKER_USER_PASSWORD` before seeding.
The Compose configuration overrides the database and Redis hosts for the
container services and does not pass the root password to the Django container.
Because the example file is copied to `.env.docker`, remove its
`DB_ROOT_PASSWORD` entry there; Compose reads the root password from the
project-root `.env` and explicitly blanks it for the Django container.

Do not point `MYSQL_DATA_DIR` at an existing database directory unless you
intend to continue using that database. MySQL initialization variables do not
change credentials in an already-initialized data directory. In particular,
`DB_ROOT_PASSWORD` must match the root password already stored in MySQL or the
authenticated database healthcheck will fail. Rotate the MySQL root account
before changing this value for an existing database.

## Initialize MySQL and apply migrations

For a new database, set `MYSQL_DATA_DIR` to a new, empty directory. This keeps
any previous database directory intact. Validate the Compose configuration,
then start MySQL and Redis:

```powershell
docker compose config --quiet
docker compose up -d db redis
docker compose ps
```

Wait until both services report `healthy`. On an empty MySQL data directory,
the image runs the initialization script in
`deploy/mysql/init/00-grant-test-db.sh`. It grants the application user
privileges on databases matching `test_%`, which Django needs to create its
temporary test database.

For a non-empty data directory, MySQL does not rerun initialization scripts.
If the test-database grant is missing, apply it once after MySQL is healthy:

```powershell
docker compose exec db sh /docker-entrypoint-initdb.d/00-grant-test-db.sh
```

Build the Django image and apply migrations from a one-off container before
starting Beat and the worker:

```powershell
docker compose run --build --rm --no-deps --entrypoint python web manage.py migrate
```

This ensures `django_celery_beat` and application tables exist before the
background services start. The regular `web` container also runs migrations
on startup.

## Seed fake data and start the application

Seed the main database once after migrations:

```powershell
docker compose run --rm --no-deps --entrypoint python web manage.py seed_fake_data
```

The command requires `FAKER_USER_PASSWORD` in `.env.docker`. It creates fake
users, listings, bookings, reviews, and a seeder administrator. Avoid rerunning
it on a database that already contains the intended seed data.

If a separate administrator is needed, either configure
`DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD` in `.env.docker` before
startup, or create one interactively after the application is running:

```powershell
docker compose exec web python manage.py createsuperuser
```

Start the full development stack:

```powershell
docker compose up -d --build
docker compose ps
```

Compose starts MySQL, Redis, Django, the Celery worker, and Celery Beat. The
Django application is available at <http://127.0.0.1:7000/>. Follow startup
logs when troubleshooting:

```powershell
docker compose logs -f web
docker compose logs -f celery_worker
docker compose logs -f celery_beat
```

## Run tests against MySQL

Run both suites sequentially from the running `web` container:

```powershell
docker compose exec web python manage.py test
docker compose exec web python -m pytest tests_e2e/tests/
```

`manage.py test` selects `config.settings_test`, which uses an in-memory Django
cache while retaining the configured MySQL database. Pytest also uses
`config.settings_test`. The Django test runner creates and drops a separate
`test_<MYSQL_NAME>` database; it does not use or clear the seeded development
database. Do not run these suites in parallel because both use the same test
database name.

The E2E suite runs a local Django live server inside the container. A configured
`E2E_BASE_URL` changes it to black-box mode against that external URL instead.
Keep `E2E_BASE_URL` empty for local testing.

## Stop and reset safely

Stop and remove the Compose containers while preserving the MySQL bind-mounted
data directory:

```powershell
docker compose down
```

Do not use `docker compose down -v` for routine shutdown. It removes named
volumes such as `media_data`; it does not provide a safe way to reset the
MySQL bind-mounted data.

To create a fresh database without deleting the old one:

1. Run `docker compose down`.
2. Change `MYSQL_DATA_DIR` in the project-root `.env` to a new, empty directory
   on the desired drive.
3. Repeat the MySQL initialization, migration, seeding, and startup steps above.

MySQL data stays in `MYSQL_DATA_DIR` across container removal and image rebuilds.
Redis has no named persistent data volume in the development Compose file; do
not rely on cache, broker, or result state surviving container replacement.
