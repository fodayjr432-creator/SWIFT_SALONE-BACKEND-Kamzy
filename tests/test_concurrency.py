import os
import threading
from uuid import uuid4

import pytest
from django.db import connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient

from apps.accounts.models import UserProfile
from apps.bookings.models import Booking, BookingAssignment
from apps.common.authentication import SupabaseUser
from apps.customers.models import CustomerProfile
from apps.drivers.models import DriverProfile

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="Set RUN_DB_TESTS=1 against an authorised non-production PostgreSQL/Supabase schema",
    ),
]


class ConcurrentAcceptTests(TransactionTestCase):
    def test_concurrent_accept_one_wins(self):
        user = UserProfile.objects.create(
            auth_user_id=uuid4(),
            public_id=uuid4(),
            full_name="Test User",
            account_status="active",
        )
        customer = CustomerProfile.objects.create(user=user)
        booking = Booking.objects.create(
            booking_reference=uuid4(),
            customer=customer,
            service_type="ride",
            pickup_address="Pickup",
            destination_address="Destination",
            status="requested",
        )
        driver_user = UserProfile.objects.create(
            auth_user_id=uuid4(),
            public_id=uuid4(),
            full_name="Driver User",
            account_status="active",
        )
        driver = DriverProfile.objects.create(
            user=driver_user,
            driver_code=f"DRV{uuid4().hex}",
        )
        assignment = BookingAssignment.objects.create(
            booking=booking,
            driver=driver,
            status="offered",
        )

        barrier = threading.Barrier(2)
        results = []
        results_lock = threading.Lock()

        def attempt():
            try:
                client = APIClient()
                client.force_authenticate(
                    user=SupabaseUser(
                        driver_user,
                        {"sub": str(driver_user.auth_user_id)},
                    )
                )
                barrier.wait(timeout=5)
                response = client.post(
                    f"/api/v1/drivers/driver/{assignment.id}/accept/"
                )
                with results_lock:
                    results.append(response.status_code)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        self.assertEqual(sorted(results), [200, 400])
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, "accepted")