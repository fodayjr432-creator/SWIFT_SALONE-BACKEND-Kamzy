import os
from uuid import uuid4

import pytest
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import UserProfile
from apps.audit.models import AuditLog
from apps.bookings.models import Booking, BookingAssignment
from apps.common.authentication import SupabaseUser
from apps.customers.models import CustomerProfile
from apps.deliveries.models import DeliveryProof, DeliveryRequest
from apps.drivers.models import DriverProfile
from apps.notifications.models import Notification
from apps.organizations.models import CompanyUser, TransportCompany
from apps.payments.models import Payment, PaymentTransaction, Refund
from apps.trips.models import Trip
from apps.vehicles.models import DriverVehicleAssignment, Vehicle

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="Set RUN_DB_TESTS=1 against an authorised non-production PostgreSQL/Supabase schema",
    ),
]


def _user(full_name="Test User"):
    return UserProfile.objects.create(
        auth_user_id=uuid4(),
        public_id=uuid4(),
        full_name=full_name,
        account_status="active",
    )


def _api(user):
    client = APIClient()
    client.force_authenticate(user=SupabaseUser(user, {"sub": str(user.auth_user_id)}))
    return client


def _customer(user):
    return CustomerProfile.objects.create(user=user)


def _driver(user):
    return DriverProfile.objects.create(user=user, driver_code=f"DRV{uuid4().hex}")


def _company(user, role="owner"):
    company = TransportCompany.objects.create(
        company_name=f"Company {uuid4().hex[:8]}",
        registration_number=f"REG{uuid4().hex[:10]}",
        verification_status="verified",
    )
    CompanyUser.objects.create(company=company, user=user, company_role=role)
    return company


def _vehicle(company, registration=None):
    return Vehicle.objects.create(
        company=company,
        registration_number=registration or f"V{uuid4().hex[:10]}",
        vehicle_type="motorbike",
        make="Toyota",
        model="Corolla",
        status="approved",
    )


def _booking(customer, status="requested", service_type="ride"):
    return Booking.objects.create(
        booking_reference=uuid4(),
        customer=customer,
        service_type=service_type,
        pickup_address="Pickup",
        destination_address="Destination",
        status=status,
    )


def _assignment(booking, driver, vehicle=None, status="offered"):
    return BookingAssignment.objects.create(
        booking=booking,
        driver=driver,
        vehicle=vehicle,
        status=status,
    )


class CustomerMobileIntegrationTests(TestCase):
    def test_profile_me_facade_returns_authenticated_profile(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        api = _api(customer_user)

        response = api.get("/api/v1/integrations/customer/profile/me/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["id"], customer.id)

        updated = api.patch(
            "/api/v1/integrations/customer/profile/me/",
            {"preferred_language": "English"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        customer.refresh_from_db()
        self.assertEqual(customer.preferred_language, "English")

    def test_addresses_facade_scoped_to_customer(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        other_user = _user("Other Customer")
        other_customer = _customer(other_user)
        api = _api(customer_user)

        created = api.post(
            "/api/v1/integrations/customer/addresses/",
            {"label": "Home", "address_text": "1 Main St", "is_default": True},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)

        listing = api.get("/api/v1/integrations/customer/addresses/")
        self.assertEqual(listing.status_code, 200, listing.content)
        ids = [item["id"] for item in listing.json()["results"]]
        self.assertIn(created.json()["id"], ids)

        other_api = _api(other_user)
        other_listing = other_api.get("/api/v1/integrations/customer/addresses/")
        self.assertEqual(other_listing.status_code, 200, other_listing.content)
        self.assertNotIn(created.json()["id"], [item["id"] for item in other_listing.json()["results"]])


class BookingIntegrationFacadeTests(TestCase):
    def test_assign_and_cancel_facade_delegate_to_domain_services(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer)

        owner_api = _api(owner_user)
        assign = owner_api.post(
            f"/api/v1/bookings/{booking.id}/assign/",
            {"driver_id": driver.id, "vehicle_id": vehicle.id},
            format="json",
        )
        self.assertEqual(assign.status_code, 201, assign.content)

        cancel = _api(customer_user).post(
            f"/api/v1/bookings/{booking.id}/cancel/", format="json"
        )
        self.assertEqual(cancel.status_code, 200, cancel.content)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")
        assignment = BookingAssignment.objects.get()
        self.assertEqual(assignment.status, "cancelled")
        self.assertTrue(
            Notification.objects.filter(user=customer_user, type="booking.cancelled").exists()
        )
        self.assertTrue(
            AuditLog.objects.filter(action="booking.cancelled", entity_id=str(booking.id)).exists()
        )