from .base import *  # noqa: F401,F403

import os
from urllib.parse import urlsplit, unquote

from django.core.exceptions import ImproperlyConfigured


def _database_config_from_url(database_url: str) -> dict:
    parsed = urlsplit(database_url)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname or not parsed.path.strip("/"):
        raise ImproperlyConfigured("TEST_DATABASE_URL must be a PostgreSQL connection URL.")
    query = __import__("urllib.parse", fromlist=["parse_qs"]).parse_qs(parsed.query)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname,
        "PORT": str(parsed.port or 5432),
        "OPTIONS": {"sslmode": query.get("sslmode", ["require"])[0]},
    }


# Fail closed: TEST_DATABASE_URL is required for database-backed tests.
test_database_url = os.getenv("TEST_DATABASE_URL", "").strip()
if not test_database_url:
    raise ImproperlyConfigured(
        "TEST_DATABASE_URL must be set for database-backed tests. "
        "Set it to an isolated, non-production PostgreSQL database. "
        "Do not point it at the production Supabase database."
    )

# Fail closed: refuse to point at the production database.
production_database_url = os.getenv("DATABASE_URL", "").strip()
if test_database_url == production_database_url:
    raise ImproperlyConfigured(
        "TEST_DATABASE_URL must not equal DATABASE_URL. "
        "Database-backed tests must run against an isolated test database, never production."
    )

# Also reject if the host matches the production Supabase pooler host.
prod_parsed = urlsplit(production_database_url) if production_database_url else None
test_parsed = urlsplit(test_database_url)
if prod_parsed and test_parsed.hostname == prod_parsed.hostname:
    raise ImproperlyConfigured(
        "TEST_DATABASE_URL must not use the same host as DATABASE_URL. "
        "This would point tests at the production Supabase project."
    )

DATABASES = {
    "default": _database_config_from_url(test_database_url),
}

# Django test framework: use the same database for tests (no separate test DB cloning).
DATABASES["default"]["TEST"] = {"NAME": None}

DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# Rate limiting and other settings inherited from base.
