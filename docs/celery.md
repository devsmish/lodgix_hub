# Celery in Development

The development Compose stack runs Celery as two separate services:

- `celery_worker` consumes asynchronous tasks from Redis.
- `celery_beat` reads schedules from the Django database and publishes due
  tasks to Redis using `django_celery_beat.schedulers:DatabaseScheduler`.

Both services wait for healthy MySQL and Redis. Compose supplies service
addresses (`db:3306` and `redis:6379`); do not configure them to use host-local
`127.0.0.1` addresses.

## Start and inspect services

The recommended first-time sequence—including migrations before the worker and
Beat start—is in [docker.md](./docker.md). Once the database schema is ready,
start the services with the rest of the application:

```powershell
docker compose up -d celery_worker celery_beat
docker compose ps celery_worker celery_beat
```

Compose starts their MySQL and Redis dependencies if they are not already
running. Inspect service logs with:

```powershell
docker compose logs -f celery_worker
docker compose logs -f celery_beat
```

Check that a worker is connected:

```powershell
docker compose exec celery_worker celery -A config inspect ping
```

## Tasks and schedules

The worker discovers the project's tasks, including:

- `apps.bookings.tasks.run_process_bookings`
- `apps.pricing.tasks.run_update_listing_current_price`

Beat uses `django_celery_beat` tables in MySQL. Migrations must be applied
before Beat starts. Application periodic schedules are managed through Django
Admin's **Periodic tasks** section; adding the worker and Beat services does not
create application schedules automatically. Enable a periodic task there and
confirm the task name and schedule before expecting it to run.

When diagnosing a task, check both sides: Beat logs should show it publishing a
due task, and worker logs should show the worker receiving and completing it.
Task exceptions are reported in the worker logs.

Stop the services with the full stack:

```powershell
docker compose down
```

This stops containers without deleting the MySQL data directory. See
[redis.md](./redis.md) for broker, result-backend, and cache connection details.
