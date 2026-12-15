# Redis in Development

Redis is provided by the `redis` service in `docker-compose.yml`. Start it with
the application stack or on its own:

```powershell
docker compose up -d redis
docker compose exec redis redis-cli ping
```

The expected response is `PONG`. Redis is published only on `127.0.0.1:6379`
for host-run development tools. Do not start a second Redis container with
`docker run`; use the Compose service to avoid container-name and port conflicts.

## Redis databases and addresses

The project uses two logical Redis databases:

| Purpose | Host-run address | Compose service address |
|---|---|---|
| Celery broker and result backend | `redis://127.0.0.1:6379/0` | `redis://redis:6379/0` |
| Django cache | `redis://127.0.0.1:6379/1` | `redis://redis:6379/1` |

Compose sets the service addresses for `web`, `celery_worker`, and
`celery_beat`. Inside a container, `127.0.0.1` refers to that container, not
the Redis service.

The development Redis service has no named persistent data volume. Cache
entries, queued messages, and stored task results should be treated as
disposable across container replacement.

## Tests and Redis

`config.settings_test` replaces Django's cache with `LocMemCache`, so unit-test
cache operations such as throttling do not require Redis. It retains the normal
Celery broker settings, and the E2E suite may exercise asynchronous flows.
After following the database initialization and migration steps in
[docker.md](./docker.md), start the full stack and run tests:

```powershell
docker compose up -d --build
docker compose exec web python manage.py test
docker compose exec web python -m pytest tests_e2e/tests/
```

Run the suites one at a time. See [docker.md](./docker.md) for the full setup
and shutdown sequence, and [celery.md](./celery.md) for worker and scheduler
operations.
