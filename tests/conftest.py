import os

import pytest
from django.conf import settings


def _create_test_schema():
    """Create the unmanaged domain tables in the disposable test database.

    Domain models are ``managed = False`` because the production schema is owned
    by Supabase/PostgreSQL. Test runs therefore need an equivalent local schema
    to exercise database-backed workflows. This is test-only and never points at
    a production database.
    """
    from django.db import connection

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

    existing = set(connection.introspection.table_names())
    if "bookings" in existing and "booking_assignments" in existing:
        return

    with connection.schema_editor() as editor:
        for model in order:
            editor.create_model(model)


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
