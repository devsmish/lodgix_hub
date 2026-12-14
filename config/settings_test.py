"""Test settings that use local memory for Django's cache.

The database and Celery settings are inherited from ``config.settings``. Tests
still need the configured database (MySQL when ``USE_MYSQL=True``), but do not
need Redis for Django cache operations such as DRF throttling.
"""

from .settings import *  # noqa: F401,F403

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "lodgixhub-tests",
    }
}
