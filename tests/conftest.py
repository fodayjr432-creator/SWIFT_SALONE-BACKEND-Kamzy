import pytest
from django.conf import settings


# NOTE: Do not force database access for every test. The Swift Salone backend
# targets PostgreSQL/Supabase and no live database credentials are present in
# this workspace. Tests that require the database explicitly request the
# `db` fixture or the `django_db` marker instead.
#
# The previous autouse fixture required a live PostgreSQL test database, which
# made the suite impossible to run in environments without provisioned
# credentials. Database-dependent integration tests must be run against a
# provisioned test database with the DATABASE_URL environment variable set.
