import os
from uuid import uuid4

import pytest
from django.test import TestCase
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.audit.models import AuditLog
from apps.bookings.models import BookingAssignment
from apps.bookings.services import assign_driver_to_booking, cancel_booking_for_customer
from apps.customers.models import CustomerProfile
from apps.drivers.models import DriverProfile
from apps.notifications.models import Notification
from apps.organizations.models import CompanyUser, TransportCompany
from apps.vehicles.models import Vehicle

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="Set RUN_DB_TESTS=1 against an authorised non-production PostgreSQL/Supabase schema",
    ),
]


def _user(full_name="Test User"):
    from apps.accounts.models import UserProfile

    return UserProfile.objects.create(
        auth_user_id=uuid4(),
        public_id=uuid4(),
        full_name=full_name,
        account_status="active",
    )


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
    from apps.bookings.models import Booking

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


class BookingServiceTests(TestCase):
    def test_cancel_service_cancels_offered_and_accepted_assignments_and_notifies(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        driver_user = _user("Driver")
        driver = _driver(driver_user)
        booking = _booking(customer)
        offered = _assignment(booking, driver, status="offered")
        accepted = _assignment(booking, driver, status="accepted")

        result = cancel_booking_for_customer(customer, booking.id)

        assert result.status == "cancelled"
        offered.refresh_from_db()
        accepted.refresh_from_db()
        assert offered.status == "cancelled"
        assert accepted.status == "cancelled"
        assert AuditLog.objects.filter(
            action="booking.cancelled", entity_id=str(booking.id)
        ).exists()
        assert Notification.objects.filter(
            user=customer_user, type="booking.cancelled"
        ).exists()

    def test_cancel_service_blocks_non_cancellable_status_and_scoping(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        other_customer = _customer(_user("Other Customer"))
        booking = _booking(customer, status="in_progress")

        with pytest.raises(ValidationError):
            cancel_booking_for_customer(customer, booking.id)
        assert BookingAssignment.objects.count() == 0

        with pytest.raises(NotFound):
            cancel_booking_for_customer(other_customer, booking.id)
        booking.refresh_from_db()
        assert booking.status == "in_progress"

    def test_assign_service_creates_offered_assignment_and_notifies(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer)

        assignment, booking_status = assign_driver_to_booking(
            owner_user, booking.id, driver.id, vehicle.id
        )

        assert booking_status == "assigned"
        assignment_db = BookingAssignment.objects.get(id=assignment.id)
        assert assignment_db.status == "offered"
        assert assignment_db.assigned_by == owner_user
        booking.refresh_from_db()
        assert booking.status == "assigned"
        assert Notification.objects.filter(
            user=customer_user, type="booking.assigned"
        ).exists()
        assert Notification.objects.filter(
            user=driver_user, type="assignment.offered"
        ).exists()
        assert AuditLog.objects.filter(
            action="booking.assigned", entity_id=str(booking.id)
        ).exists()

    def test_assign_service_rejects_non_managing_company_and_missing_driver(self):
        owner_user = _user("Owner")
        other_owner_user = _user("Other Owner")
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        own_company = _company(owner_user)
        own_vehicle = _vehicle(own_company)
        other_company = _company(other_owner_user)
        other_vehicle = _vehicle(other_company)
        driver = _driver(driver_user)
        booking = _booking(_customer(customer_user))

        with pytest.raises(PermissionDenied):
            assign_driver_to_booking(
                owner_user, booking.id, driver.id, other_vehicle.id
            )
        assert BookingAssignment.objects.count() == 0

        with pytest.raises(NotFound):
            assign_driver_to_booking(
                owner_user, booking.id, 999999, own_vehicle.id
            )

    def test_assign_service_rejects_active_assignment_and_duplicate_offer(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        other_driver_user = _user("Other Driver")
        customer_user = _user("Customer")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        second_vehicle = _vehicle(company, f"V{uuid4().hex[:10]}")
        driver = _driver(driver_user)
        other_driver = _driver(other_driver_user)
        customer = _customer(customer_user)

        active_booking = _booking(customer)
        _assignment(active_booking, driver, status="active")
        with pytest.raises(ValidationError):
            assign_driver_to_booking(
                owner_user, active_booking.id, other_driver.id, second_vehicle.id
            )

        offered_booking = _booking(customer)
        _assignment(offered_booking, driver, status="offered")
        with pytest.raises(ValidationError):
            assign_driver_to_booking(
                owner_user, offered_booking.id, driver.id, vehicle.id
            )
        assert BookingAssignment.objects.filter(
            booking=offered_booking, driver=driver, status="offered"
        ).count() == 1