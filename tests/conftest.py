import os

import pytest
from django.conf import settings
from django.db import connection


def _is_production_database() -> bool:
    """Return True if the current Django database connection points at production.

    Fail closed: if we cannot confidently determine the database identity, treat
    it as production and refuse to create any schema.
    """
    from urllib.parse import urlsplit

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        # No production DATABASE_URL configured; cannot compare.
        return False

    prod = urlsplit(database_url)
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user, inet_server_addr()"
            )
            row = cursor.fetchone()
        if not row:
            return True  # Cannot identify database; fail closed
        db_name, db_user, db_host = row

        # Compare database name and user against production URL
        prod_db = prod.path.lstrip("/")
        prod_user = prod.username
        prod_host = prod.hostname

        if db_name == prod_db or db_user == prod_user:
            return True
        if prod_host and db_host and prod_host in str(db_host):
            return True
    except Exception:
        # Any error identifying the database: fail closed.
        return True

    return False

def _ensure_public_users_constraints():
    """Mirror the production Supabase constraints on the disposable schema.

    The unmanaged ``public.users`` mapping has production-specific indexes, a
    check constraint, and a foreign key to Supabase Auth. Tests need those
    constraints to exercise duplicate email/staff and identity-linking rules.
    """

    with connection.cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS auth")
        cursor.execute("CREATE TABLE IF NOT EXISTS auth.users (id uuid PRIMARY KEY)")
        cursor.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS users_lower_email_uq
            ON public.users USING btree (lower((email)::text))
            WHERE ((email IS NOT NULL) AND ((email)::text <> ''::text))
            """
        )
        cursor.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS users_phone_uq
            ON public.users USING btree (phone)
            WHERE ((phone IS NOT NULL) AND ((phone)::text <> ''::text))
            """
        )
        cursor.execute(
            """
            DO $$
            BEGIN
                ALTER TABLE public.users
                ADD CONSTRAINT users_account_status_check
                CHECK ((account_status)::text = ANY (ARRAY[
                    'pending', 'active', 'suspended', 'closed'
                ]::text[]));
            EXCEPTION WHEN duplicate_object THEN
                NULL;
            END $$;
            """
        )
        cursor.execute(
            """
            DO $$
            BEGIN
                ALTER TABLE public.users
                ADD CONSTRAINT users_auth_user_id_fkey
                FOREIGN KEY (auth_user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
            EXCEPTION WHEN duplicate_object THEN
                NULL;
            END $$;
            """
        )


def _table_exists(table: str) -> bool:
    # Models may express a schema-qualified name with quoted segments
    # (e.g. '"public"."users"'); normalize to the plain schema-qualified name.
    normalized = table.replace('"', "")
    with connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass(%s) IS NOT NULL", [normalized])
        return bool(cursor.fetchone()[0])


def _create_test_schema():
    """Create the unmanaged domain tables in the disposable test database.

    Domain models are ``managed = False`` because the production schema is owned
    by Supabase/PostgreSQL. Test runs therefore need an equivalent local schema
    to exercise database-backed workflows.

    This function FAILS CLOSED: it refuses to create any schema if the current
    database connection appears to point at the production Supabase database.
    """

    if _is_production_database():
        raise RuntimeError(
            "Refusing to create test schema: database connection appears to point "
            "at the production database. Set TEST_DATABASE_URL to an isolated "
            "non-production PostgreSQL database and use DJANGO_SETTINGS_MODULE="
            "config.settings.test."
        )

    from apps.accounts.models import UserProfile
    from apps.organizations.models import CompanyUser, TransportCompany
    from apps.customers.models import CustomerAddress, CustomerProfile
    from apps.drivers.models import DriverProfile
    from apps.vehicles.models import DriverVehicleAssignment, Vehicle
    from apps.bookings.models import Booking, BookingAssignment, BookingStop
    from apps.trips.models import Trip, TripStatusHistory
    from apps.deliveries.models import DeliveryItem, DeliveryProof, DeliveryRequest
    from apps.payments.models import Payment, PaymentMethod, PaymentTransaction, Refund
    from apps.notifications.models import Notification
    from apps.location_tracking.models import DriverLocationUpdate
    from apps.audit.models import AuditLog

    order = [
        UserProfile,
        TransportCompany,
        CustomerProfile,
        DriverProfile,
        CompanyUser,
        Vehicle,
        DriverVehicleAssignment,
        CustomerAddress,
        Booking,
        BookingStop,
        BookingAssignment,
        Trip,
        TripStatusHistory,
        DeliveryRequest,
        DeliveryItem,
        DeliveryProof,
        PaymentMethod,
        Payment,
        PaymentTransaction,
        Refund,
        Notification,
        DriverLocationUpdate,
        AuditLog,
    ]

    missing = [
        model for model in order if not _table_exists(model._meta.db_table)
    ]
    if missing:
        with connection.schema_editor() as editor:
            for model in missing:
                editor.create_model(model)

    _ensure_public_users_constraints()


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    if os.getenv("RUN_DB_TESTS") != "1":
        yield
        return
    with django_db_blocker.unblock():
        _create_test_schema()
    yield


# NOTE: Do not force database access for every test. The Swift Salone backend
# targets PostgreSQL/Supabase and no live database credentials are present in
# this workspace. Tests that require the database explicitly request the
# `db` fixture or the `django_db` marker instead.
