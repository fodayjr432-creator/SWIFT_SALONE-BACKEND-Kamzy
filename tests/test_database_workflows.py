import os
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import UserProfile
from apps.bookings.models import Booking, BookingAssignment
from apps.common.authentication import SupabaseUser
from apps.customers.models import CustomerProfile
from apps.drivers.models import DriverProfile
from apps.trips.models import Trip, TripStatusHistory

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="Set RUN_DB_TESTS=1 against an authorised non-production PostgreSQL/Supabase schema",
    ),
]


def _user(status="active"):
    return UserProfile.objects.create(
        auth_user_id=uuid4(),
        public_id=uuid4(),
        full_name="Test User",
        account_status=status,
    )


def _customer(user):
    return CustomerProfile.objects.create(user=user)


def _driver(user):
    return DriverProfile.objects.create(user=user, driver_code=f"DRV{uuid4().hex}")


def _booking(customer, status="requested"):
    return Booking.objects.create(
        booking_reference=uuid4(),
        customer=customer,
        service_type="ride",
        pickup_address="Pickup",
        destination_address="Destination",
        status=status,
    )


def _assignment(booking, driver, status="offered"):
    return BookingAssignment.objects.create(booking=booking, driver=driver, status=status)


def _trip(booking, driver, status="not_started"):
    return Trip.objects.create(booking=booking, driver=driver, status=status)


def _api(user):
    client = APIClient()
    client.force_authenticate(user=SupabaseUser(user, {"sub": str(user.auth_user_id)}))
    return client


class BookingAtomicityTests(TestCase):
    def test_booking_creation_rolls_back_when_stop_creation_fails(self):
        user = _user()
        customer = _customer(user)
        payload = {
            "service_type": "ride",
            "pickup_address": "Pickup",
            "destination_address": "Destination",
            "stops": [{"stop_order": 0, "address_text": "Stop"}],
        }

        with patch(
            "apps.bookings.api.views.BookingStop.objects.create",
            side_effect=RuntimeError("stop failure"),
        ):
            response = _api(user).post("/api/v1/bookings/", payload, format="json")

        self.assertEqual(response.status_code, 500, response.content)
        self.assertEqual(Booking.objects.count(), 0)

    def test_cancelled_booking_cannot_be_cancelled_again(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="cancelled")

        response = _api(user).post(f"/api/v1/bookings/{booking.id}/cancel/")

        self.assertEqual(response.status_code, 400)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")

    def test_completed_booking_cannot_be_cancelled(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="completed")

        response = _api(user).post(f"/api/v1/bookings/{booking.id}/cancel/")

        self.assertEqual(response.status_code, 400)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "completed")


class DriverAssignmentStateTests(TestCase):
    def test_accept_offered_assignment_updates_booking(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="requested")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "offered")

        response = _api(driver_user).post(f"/api/v1/drivers/driver/{assignment.id}/accept/")

        self.assertEqual(response.status_code, 200)
        booking.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(booking.status, "accepted")
        self.assertEqual(assignment.status, "accepted")

    def test_second_accept_after_accept_is_rejected(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="requested")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "offered")
        api = _api(driver_user)

        first = api.post(f"/api/v1/drivers/driver/{assignment.id}/accept/")
        second = api.post(f"/api/v1/drivers/driver/{assignment.id}/accept/")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, "accepted")


class TripTransitionTests(TestCase):
    def test_start_requires_accepted_assignment(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "offered")
        trip = _trip(booking, driver, "not_started")

        response = _api(driver_user).post(f"/api/v1/trips/{trip.id}/start/")

        self.assertEqual(response.status_code, 400)
        trip.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(trip.status, "not_started")
        self.assertEqual(assignment.status, "offered")

    def test_start_with_accepted_assignment_updates_trip_and_assignment(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "accepted")
        trip = _trip(booking, driver, "not_started")

        response = _api(driver_user).post(f"/api/v1/trips/{trip.id}/start/")

        self.assertEqual(response.status_code, 200)
        trip.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(trip.status, "in_progress")
        self.assertIsNotNone(trip.started_at)
        self.assertEqual(assignment.status, "active")
        self.assertEqual(TripStatusHistory.objects.count(), 1)

    def test_start_rolls_back_when_history_write_fails(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "accepted")
        trip = _trip(booking, driver, "not_started")

        with patch(
            "apps.trips.api.views.TripStatusHistory.objects.create",
            side_effect=RuntimeError("history failure"),
        ):
            response = _api(driver_user).post(f"/api/v1/trips/{trip.id}/start/")

        self.assertEqual(response.status_code, 500)
        trip.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(trip.status, "not_started")
        self.assertEqual(assignment.status, "accepted")
        self.assertEqual(TripStatusHistory.objects.count(), 0)

    def test_complete_in_progress_trip(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        assignment = _assignment(booking, driver, "active")
        trip = _trip(booking, driver, "in_progress")

        response = _api(driver_user).post(f"/api/v1/trips/{trip.id}/complete/")

        self.assertEqual(response.status_code, 200)
        trip.refresh_from_db()
        self.assertEqual(trip.status, "completed")
        self.assertIsNotNone(trip.completed_at)
        self.assertEqual(TripStatusHistory.objects.count(), 1)


class RouteEquivalenceTests(TestCase):
    def test_booking_canonical_and_legacy_lists_are_equivalent(self):
        user = _user()
        customer = _customer(user)
        _booking(customer)

        canonical = _api(user).get("/api/v1/bookings/")
        legacy = _api(user).get("/api/v1/bookings/bookings/")

        self.assertEqual(canonical.status_code, 200)
        self.assertEqual(legacy.status_code, 200)
        self.assertEqual(canonical.json(), legacy.json())

    def test_trip_canonical_and_legacy_lists_are_equivalent(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        _trip(booking, driver, "not_started")

        canonical = _api(driver_user).get("/api/v1/trips/")
        legacy = _api(driver_user).get("/api/v1/trips/trips/")

        self.assertEqual(canonical.status_code, 200)
        self.assertEqual(legacy.status_code, 200)
        self.assertEqual(canonical.json(), legacy.json())


class DriverPaginationTests(TestCase):
    def test_default_assignment_list_is_unpaginated(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        for index in range(30):
            _assignment(booking, driver, "offered")

        response = _api(driver_user).get("/api/v1/drivers/driver/assignments/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 30)

    def test_opt_in_assignment_pagination(self):
        user = _user()
        customer = _customer(user)
        booking = _booking(customer, status="accepted")
        driver_user = _user()
        driver = _driver(driver_user)
        for index in range(30):
            _assignment(booking, driver, "offered")

        response = _api(driver_user).get(
            "/api/v1/drivers/driver/assignments/?page=1&page_size=25"
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 30)
        self.assertEqual(len(payload["results"]), 25)
        self.assertIsNotNone(payload["next"])