#!/usr/bin/env python
"""
Swift Salone Backend — Phase 2 Performance Analysis
Measurement script using Python stdlib only (no new dependencies).

Measures:
- API p50/p95/p99 latency per endpoint
- Database query count per endpoint
- Concurrent request behavior
- Driver location event throughput
- Dispatch processing duration

Usage (with disposable PostgreSQL):
  $env:DJANGO_SECRET_KEY = "test-key"
  $env:DATABASE_URL = "postgres://postgres@127.0.0.1:5433/swift_salone_test?sslmode=disable"
  $env:RUN_DB_TESTS = "1"
  python tools/phase2_performance_measurement.py
"""
from __future__ import annotations

import json
import os
import statistics
import threading
import time
import uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from decimal import Decimal

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
os.environ.setdefault("DJANGO_SECRET_KEY", "phase2-perf-test-key-not-for-production")
os.environ.setdefault("DATABASE_URL", "postgres://postgres@127.0.0.1:5433/swift_salone_test?sslmode=disable")
os.environ.setdefault("RUN_DB_TESTS", "1")
os.environ.setdefault("DJANGO_DEBUG", "true")

import django
django.setup()

from django.conf import settings
settings.ALLOWED_HOSTS = ["*"]

from django.db import connection, reset_queries
from rest_framework.test import APIClient
from django.utils import timezone

from apps.accounts.models import UserProfile
from apps.audit.models import AuditLog
from apps.bookings.models import Booking, BookingAssignment
from apps.customers.models import CustomerProfile
from apps.deliveries.models import DeliveryRequest
from apps.drivers.models import DriverProfile
from apps.location_tracking.models import DriverLocationUpdate
from apps.notifications.models import Notification
from apps.organizations.models import CompanyUser, TransportCompany
from apps.payments.models import Payment, PaymentMethod, Refund
from apps.trips.models import Trip
from apps.vehicles.models import DriverVehicleAssignment, Vehicle


def percentile(sorted_data, p):
    if not sorted_data:
        return 0.0
    k = (len(sorted_data) - 1) * (p / 100.0)
    f = int(k)
    c = f + 1
    if c >= len(sorted_data):
        return float(sorted_data[-1])
    d = k - f
    return float(sorted_data[f] * (1 - d) + sorted_data[c] * d)


def percentile_dict(times_ms):
    sorted_times = sorted(times_ms)
    return {
        "count": len(sorted_times),
        "min_ms": round(min(sorted_times), 2),
        "p50_ms": round(percentile(sorted_times, 50), 2),
        "p95_ms": round(percentile(sorted_times, 95), 2),
        "p99_ms": round(percentile(sorted_times, 99), 2),
        "max_ms": round(max(sorted_times), 2),
        "avg_ms": round(statistics.mean(sorted_times), 2),
    }


class PerfRunner:
    def __init__(self):
        self.client = APIClient()
        self.results = defaultdict(list)
        self.query_counts = defaultdict(list)
        self.errors = defaultdict(int)
        self.status_codes = defaultdict(lambda: defaultdict(int))
        self._debug_done = False

    def _measure(self, name, fn, *args, **kwargs):
        reset_queries()
        start = time.perf_counter()
        try:
            result = fn(*args, **kwargs)
            elapsed_ms = (time.perf_counter() - start) * 1000
            query_count = len(connection.queries)
            status = getattr(result, "status_code", 0)
            self.results[name].append(elapsed_ms)
            self.query_counts[name].append(query_count)
            self.status_codes[name][status] += 1
            if status == 400 and not self._debug_done:
                try:
                    body = result.json()
                    print(f"\n[DEBUG] {name} 400 response: {body}")
                except Exception:
                    print(f"\n[DEBUG] {name} 400 response (non-json): {getattr(result, 'content', b'')[:500]}")
                self._debug_done = True
            return result, elapsed_ms, query_count
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.errors[name] += 1
            self.results[name].append(elapsed_ms)
            self.query_counts[name].append(len(connection.queries))
            self.status_codes[name][0] += 1
            if not self._debug_done:
                print(f"\n[DEBUG] {name} raised: {exc}")
                self._debug_done = True
            raise exc

    def summary(self):
        print("\n" + "=" * 100)
        print("PHASE 2 PERFORMANCE BASELINE — ENDPOINT LATENCY & QUERY COUNTS")
        print("=" * 100)
        print(
            f"{'Endpoint':<42} {'Count':>6} {'P50(ms)':>9} {'P95(ms)':>9} {'P99(ms)':>9} "
            f"{'Max(ms)':>9} {'AvgQ':>7} {'MaxQ':>7} {'Errors':>7}"
        )
        print("-" * 100)
        for name in sorted(self.results.keys()):
            times = self.results[name]
            p = percentile_dict(times)
            qcs = self.query_counts[name]
            statuses = dict(self.status_codes[name])
            print(
                f"{name:<42} {p['count']:>6} {p['p50_ms']:>9} {p['p95_ms']:>9} {p['p99_ms']:>9} "
                f"{p['max_ms']:>9} {statistics.mean(qcs):>7.1f} {max(qcs):>7} {self.errors[name]:>7}  {statuses}"
            )
        print()


# ---------------------------------------------------------------------------
# Test data factory
# ---------------------------------------------------------------------------

def make_user(full_name, role="customer"):
    auth_uid = uuid.uuid4()
    return UserProfile.objects.create(
        auth_user_id=auth_uid,
        public_id=uuid.uuid4(),
        full_name=full_name,
        account_status="active",
    )


def make_customer(user):
    return CustomerProfile.objects.create(user=user)


def make_driver(user):
    return DriverProfile.objects.create(
        user=user,
        driver_code=f"DRV{uuid.uuid4().hex[:10]}",
        verification_status="verified",
        availability_status="available",
    )


def make_company(user, role="owner"):
    company = TransportCompany.objects.create(
        company_name=f"Co-{uuid.uuid4().hex[:8]}",
        registration_number=f"REG{uuid.uuid4().hex[:10]}",
        verification_status="verified",
    )
    CompanyUser.objects.create(company=company, user=user, company_role=role)
    return company


def make_vehicle(company, registration=None):
    return Vehicle.objects.create(
        company=company,
        registration_number=registration or f"V{uuid.uuid4().hex[:10]}",
        vehicle_type="motorbike",
        make="Toyota",
        model="Corolla",
        status="approved",
    )


def make_booking(customer, status="requested", service_type="ride"):
    return Booking.objects.create(
        booking_reference=uuid.uuid4(),
        customer=customer,
        service_type=service_type,
        pickup_address="Pickup",
        destination_address="Destination",
        status=status,
        estimated_fare=Decimal("50000.00"),
        final_fare=None,
        currency="SLE",
    )


def make_assignment(booking, driver, vehicle, status="offered"):
    return BookingAssignment.objects.create(
        booking=booking,
        driver=driver,
        vehicle=vehicle,
        status=status,
    )


def make_trip(booking, driver, vehicle, status="not_started"):
    return Trip.objects.create(
        booking=booking,
        driver=driver,
        vehicle=vehicle,
        status=status,
    )


def make_delivery(booking, status="requested"):
    return DeliveryRequest.objects.create(
        booking=booking,
        sender_name="Sender",
        recipient_name="Recipient",
        parcel_description="Parcel",
        status=status,
    )


def setup_test_data():
    """Create a consistent dataset for performance measurements."""
    print("Setting up test data...")

    customer_user = make_user("Perf Customer", "customer")
    driver_user = make_user("Perf Driver", "driver")
    owner_user = make_user("Perf Owner", "owner")
    manager_user = make_user("Perf Manager", "manager")
    dispatcher_user = make_user("Perf Dispatcher", "dispatcher")

    customer = make_customer(customer_user)
    driver = make_driver(driver_user)

    company = make_company(owner_user, "owner")
    CompanyUser.objects.create(company=company, user=manager_user, company_role="manager")
    CompanyUser.objects.create(company=company, user=dispatcher_user, company_role="dispatcher")

    vehicle = make_vehicle(company)

    assignment = DriverVehicleAssignment.objects.create(
        driver=driver,
        vehicle=vehicle,
    )

    bookings = []
    for i in range(20):
        b = make_booking(customer, status="requested" if i % 2 == 0 else "accepted")
        bookings.append(b)

    active_booking = make_booking(customer, status="accepted")
    active_assignment = make_assignment(active_booking, driver, vehicle, status="accepted")
    trip = make_trip(active_booking, driver, vehicle, status="not_started")

    completed_booking = make_booking(customer, status="completed")
    completed_booking.final_fare = Decimal("75000.00")
    completed_booking.save(update_fields=["final_fare"])
    completed_assignment = make_assignment(completed_booking, driver, vehicle, status="completed")

    delivery_booking = make_booking(customer, status="assigned")
    delivery = make_delivery(delivery_booking, status="assigned")
    delivery_assignment = make_assignment(delivery_booking, driver, vehicle, status="accepted")

    for i in range(100):
        DriverLocationUpdate.objects.create(
            driver=driver,
            latitude=Decimal("8.4500000"),
            longitude=Decimal("-13.2300000"),
            accuracy_meters=Decimal("10.00"),
            speed_kmh=Decimal("45.00"),
            heading_degrees=Decimal("180.00"),
        )

    print(
        f"Test data ready: {UserProfile.objects.count()} users, "
        f"{Booking.objects.count()} bookings, "
        f"{DriverLocationUpdate.objects.count()} location updates"
    )
    return {
        "customer_user": customer_user,
        "customer": customer,
        "driver_user": driver_user,
        "driver": driver,
        "owner_user": owner_user,
        "manager_user": manager_user,
        "dispatcher_user": dispatcher_user,
        "company": company,
        "vehicle": vehicle,
        "bookings": bookings,
        "active_booking": active_booking,
        "active_assignment": active_assignment,
        "trip": trip,
        "completed_booking": completed_booking,
        "completed_assignment": completed_assignment,
        "delivery_booking": delivery_booking,
        "delivery": delivery,
        "delivery_assignment": delivery_assignment,
    }


# ---------------------------------------------------------------------------
# Authentication measurement (uses force_authenticate to bypass Supabase JWT)
# ---------------------------------------------------------------------------

from apps.common.authentication import SupabaseUser

def _auth_client(runner, user):
    # user is a UserProfile; wrap in SupabaseUser for force_authenticate
    supa_user = SupabaseUser(user, {"sub": str(user.auth_user_id)})
    client = APIClient()
    client.force_authenticate(user=supa_user)
    return client


def measure_auth(runner, data):
    """Measure authenticated request overhead (profile resolution)."""
    client = _auth_client(runner, data["customer_user"])

    def fn():
        reset_queries()
        return client.get("/api/v1/customers/profile/me/")

    runner._measure("auth: profile/me", fn)


# ---------------------------------------------------------------------------
# Booking endpoints
# ---------------------------------------------------------------------------

def measure_booking_list(runner, data):
    client = _auth_client(runner, data["customer_user"])

    def fn():
        return client.get("/api/v1/bookings/")

    runner._measure("booking: list", fn)


def measure_booking_create(runner, data):
    client = _auth_client(runner, data["customer_user"])

    def fn():
        return client.post(
            "/api/v1/bookings/",
            {
                "service_type": "ride",
                "pickup_address": "Perf Pickup",
                "destination_address": "Perf Destination",
                "stops": [],
            },
            format="json",
        )

    runner._measure("booking: create", fn)


def measure_booking_assign(runner, data):
    client = _auth_client(runner, data["owner_user"])

    booking = make_booking(data["customer"], status="requested")

    def fn():
        return client.post(
            f"/api/v1/bookings/{booking.id}/assign/",
            {"driver_id": data["driver"].id, "vehicle_id": data["vehicle"].id},
            format="json",
        )

    runner._measure("booking: assign", fn)


def measure_booking_cancel(runner, data):
    client = _auth_client(runner, data["customer_user"])

    booking = make_booking(data["customer"], status="requested")

    def fn():
        return client.post(f"/api/v1/bookings/{booking.id}/cancel/", format="json")

    runner._measure("booking: cancel", fn)


# ---------------------------------------------------------------------------
# Trip endpoints
# ---------------------------------------------------------------------------

def measure_trip_start(runner, data):
    client = _auth_client(runner, data["driver_user"])

    booking = make_booking(data["customer"], status="accepted")
    assignment = make_assignment(booking, data["driver"], data["vehicle"], status="accepted")
    trip = make_trip(booking, data["driver"], data["vehicle"], status="not_started")

    def fn():
        return client.post(f"/api/v1/trips/{trip.id}/start/", format="json")

    runner._measure("trip: start", fn)


def measure_trip_complete(runner, data):
    client = _auth_client(runner, data["driver_user"])

    booking = make_booking(data["customer"], status="accepted")
    assignment = make_assignment(booking, data["driver"], data["vehicle"], status="accepted")
    trip = make_trip(booking, data["driver"], data["vehicle"], status="in_progress")

    def fn():
        return client.post(f"/api/v1/trips/{trip.id}/complete/", format="json")

    runner._measure("trip: complete", fn)


def measure_trip_list(runner, data):
    client = _auth_client(runner, data["driver_user"])

    def fn():
        return client.get("/api/v1/trips/")

    runner._measure("trip: list", fn)


# ---------------------------------------------------------------------------
# Delivery endpoints
# ---------------------------------------------------------------------------

def measure_delivery_assign(runner, data):
    client = _auth_client(runner, data["owner_user"])

    booking = make_booking(data["customer"], status="requested")
    delivery = make_delivery(booking, status="requested")

    def fn():
        return client.post(
            f"/api/v1/deliveries/delivery-requests/{delivery.id}/assign/",
            {"driver_id": data["driver"].id, "vehicle_id": data["vehicle"].id},
            format="json",
        )

    runner._measure("delivery: assign", fn)


def measure_delivery_pickup(runner, data):
    client = _auth_client(runner, data["driver_user"])

    booking = make_booking(data["customer"], status="assigned")
    assignment = make_assignment(booking, data["driver"], data["vehicle"], status="accepted")
    delivery = make_delivery(booking, status="assigned")

    def fn():
        return client.post(
            f"/api/v1/deliveries/delivery-requests/{delivery.id}/pickup/", format="json"
        )

    runner._measure("delivery: pickup", fn)


def measure_delivery_delivered(runner, data):
    client = _auth_client(runner, data["driver_user"])

    booking = make_booking(data["customer"], status="assigned")
    assignment = make_assignment(booking, data["driver"], data["vehicle"], status="accepted")
    delivery = make_delivery(booking, status="picked_up")

    def fn():
        return client.post(
            f"/api/v1/deliveries/delivery-requests/{delivery.id}/delivered/",
            {"proof_type": "photo", "recipient_name": "Perf Recipient"},
            format="json",
        )

    runner._measure("delivery: delivered", fn)


def measure_delivery_list(runner, data):
    client = _auth_client(runner, data["customer_user"])

    def fn():
        return client.get("/api/v1/deliveries/delivery-requests/")

    runner._measure("delivery: list", fn)


# ---------------------------------------------------------------------------
# Driver location
# ---------------------------------------------------------------------------

def measure_location_create(runner, data):
    client = _auth_client(runner, data["driver_user"])

    def fn():
        return client.post(
            "/api/v1/drivers/location/",
            {
                "latitude": "8.4600000",
                "longitude": "-13.2400000",
                "accuracy_meters": 10,
                "speed_kmh": 50.0,
                "heading_degrees": 180.0,
            },
            format="json",
        )

    runner._measure("location: create", fn)


def measure_location_list(runner, data):
    client = _auth_client(runner, data["driver_user"])

    def fn():
        return client.get("/api/v1/drivers/location/")

    runner._measure("location: list", fn)


# ---------------------------------------------------------------------------
# Fleet management
# ---------------------------------------------------------------------------

def measure_fleet_me(runner, data):
    client = _auth_client(runner, data["owner_user"])

    def fn():
        return client.get("/api/v1/fleet/me/")

    runner._measure("fleet: me", fn)


def measure_fleet_companies(runner, data):
    client = _auth_client(runner, data["owner_user"])

    def fn():
        return client.get("/api/v1/fleet/companies/")

    runner._measure("fleet: companies", fn)


def measure_fleet_vehicles(runner, data):
    client = _auth_client(runner, data["owner_user"])

    def fn():
        return client.get("/api/v1/fleet/vehicles/")

    runner._measure("fleet: vehicles", fn)


def measure_fleet_assignments(runner, data):
    client = _auth_client(runner, data["owner_user"])

    def fn():
        return client.get("/api/v1/fleet/assignments/")

    runner._measure("fleet: assignments", fn)


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

def measure_cash_settlement(runner, data):
    client = _auth_client(runner, data["driver_user"])

    def fn():
        return client.post(
            "/api/v1/payments/cash/",
            {
                "booking_id": data["completed_booking"].id,
                "idempotency_key": f"perf-cash-{uuid.uuid4()}",
            },
            format="json",
        )

    runner._measure("payment: cash_settlement", fn)


def measure_payment_history(runner, data):
    client = _auth_client(runner, data["customer_user"])

    def fn():
        return client.get("/api/v1/payments/")

    runner._measure("payment: history", fn)


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def measure_notification_list(runner, data):
    client = _auth_client(runner, data["customer_user"])

    for i in range(10):
        Notification.objects.create(
            user=data["customer"].user,
            type="test.notification",
            title="Test",
            message="Perf test notification",
            status="unread",
        )

    def fn():
        return client.get("/api/v1/notifications/")

    runner._measure("notification: list", fn)


def measure_notification_unread_count(runner, data):
    client = _auth_client(runner, data["customer_user"])

    def fn():
        return client.get("/api/v1/notifications/unread_count/")

    runner._measure("notification: unread_count", fn)


# ---------------------------------------------------------------------------
# Location throughput test
# ---------------------------------------------------------------------------

def measure_location_throughput(runner, data):
    """Measure driver location events processed per second."""
    client = _auth_client(runner, data["driver_user"])

    count = 200
    latencies = []
    errors = 0
    statuses = defaultdict(int)
    start = time.perf_counter()

    for i in range(count):
        try:
            t0 = time.perf_counter()
            resp = client.post(
                "/api/v1/drivers/location/",
                {
                    "latitude": f"8.45{i % 1000000}",
                    "longitude": f"-13.23{i % 1000000}",
                    "accuracy_meters": 10,
                    "speed_kmh": 45.0,
                    "heading_degrees": 180.0,
                },
                format="json",
            )
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000)
            statuses[resp.status_code] += 1
            if resp.status_code not in (200, 201):
                errors += 1
        except Exception:
            errors += 1
            statuses[0] += 1

    total_s = time.perf_counter() - start
    events_per_sec = count / total_s if total_s > 0 else 0

    print("\n" + "=" * 80)
    print("DRIVER LOCATION THROUGHPUT TEST")
    print("=" * 80)
    print(f"  Events sent: {count}")
    print(f"  Total time: {total_s:.3f}s")
    print(f"  Events/second: {events_per_sec:.1f}")
    print(f"  Errors: {errors}")
    print(f"  Status codes: {dict(statuses)}")
    if latencies:
        sorted_lat = sorted(latencies)
        print(f"  P50 latency: {percentile(sorted_lat, 50):.2f}ms")
        print(f"  P95 latency: {percentile(sorted_lat, 95):.2f}ms")
        print(f"  P99 latency: {percentile(sorted_lat, 99):.2f}ms")
    print()


# ---------------------------------------------------------------------------
# Concurrency test
# ---------------------------------------------------------------------------

def measure_concurrent_booking_create(runner, data):
    """Measure concurrent booking creation behavior."""

    def create_one(_):
        c = APIClient()
        supa_user = SupabaseUser(data["customer_user"], {"sub": str(data["customer_user"].auth_user_id)})
        c.force_authenticate(user=supa_user)
        reset_queries()
        t0 = time.perf_counter()
        try:
            resp = c.post(
                "/api/v1/bookings/",
                {
                    "service_type": "ride",
                    "pickup_address": f"Concurrent Pickup {uuid.uuid4().hex[:8]}",
                    "destination_address": "Concurrent Destination",
                    "stops": [],
                },
                format="json",
            )
            t1 = time.perf_counter()
            return {
                "status": resp.status_code,
                "latency_ms": (t1 - t0) * 1000,
                "queries": len(connection.queries),
                "error": None,
            }
        except Exception as exc:
            t1 = time.perf_counter()
            return {
                "status": 0,
                "latency_ms": (t1 - t0) * 1000,
                "queries": len(connection.queries),
                "error": str(exc),
            }

    concurrency_levels = [1, 5, 10, 20]
    print("\n" + "=" * 80)
    print("CONCURRENT BOOKING CREATION TEST")
    print("=" * 80)

    for level in concurrency_levels:
        requests_per_level = 20
        latencies = []
        errors = 0
        status_codes = defaultdict(int)
        total_start = time.perf_counter()

        with ThreadPoolExecutor(max_workers=level) as executor:
            futures = [executor.submit(create_one, i) for i in range(requests_per_level)]
            for future in as_completed(futures):
                result = future.result()
                latencies.append(result["latency_ms"])
                status_codes[result["status"]] += 1
                if result["error"]:
                    errors += 1

        total_s = time.perf_counter() - total_start
        rps = requests_per_level / total_s if total_s > 0 else 0
        sorted_lat = sorted(latencies)

        print(
            f"  Concurrency={level:<3} Requests={requests_per_level:<3} "
            f"RPS={rps:>6.1f} P50={percentile(sorted_lat, 50):>7.2f}ms "
            f"P95={percentile(sorted_lat, 95):>7.2f}ms P99={percentile(sorted_lat, 99):>7.2f}ms "
            f"Errors={errors:<3} Status={dict(status_codes)}"
        )

    print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("Swift Salone Backend — Phase 2 Performance Analysis")
    print("=" * 100)
    print(f"Python: {sys.version}")
    print(f"Django: {django.get_version()}")
    print(f"Database: {connection.settings_dict['NAME']}@{connection.settings_dict['HOST']}:{connection.settings_dict['PORT']}")
    print(f"Engine: {connection.settings_dict['ENGINE']}")
    print()

    # Check database connectivity
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        print("Database connection: OK")
    except Exception as exc:
        print(f"Database connection: FAILED — {exc}")
        return

    data = setup_test_data()
    runner = PerfRunner()

    print("\nRunning endpoint performance measurements...")
    print("-" * 100)

    measure_auth(runner, data)
    measure_booking_list(runner, data)
    measure_booking_create(runner, data)
    measure_booking_assign(runner, data)
    measure_booking_cancel(runner, data)
    measure_trip_start(runner, data)
    measure_trip_complete(runner, data)
    measure_trip_list(runner, data)
    measure_delivery_assign(runner, data)
    measure_delivery_pickup(runner, data)
    measure_delivery_delivered(runner, data)
    measure_delivery_list(runner, data)
    measure_location_create(runner, data)
    measure_location_list(runner, data)
    measure_fleet_me(runner, data)
    measure_fleet_companies(runner, data)
    measure_fleet_vehicles(runner, data)
    measure_fleet_assignments(runner, data)
    measure_cash_settlement(runner, data)
    measure_payment_history(runner, data)
    measure_notification_list(runner, data)
    measure_notification_unread_count(runner, data)

    runner.summary()
    measure_location_throughput(runner, data)
    measure_concurrent_booking_create(runner, data)

    print("\nPhase 2 Performance Analysis measurement complete.")
    print("No source code was modified. No dependencies were installed.")


if __name__ == "__main__":
    main()