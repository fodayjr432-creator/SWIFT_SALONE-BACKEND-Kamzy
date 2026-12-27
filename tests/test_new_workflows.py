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


class DriverProfileAndLocationTests(TestCase):
    def test_driver_can_update_only_availability_and_location_is_scoped(self):
        driver_user = _user("Driver")
        driver = _driver(driver_user)
        other_user = _user("Other Driver")
        _driver(other_user)

        api = _api(driver_user)
        response = api.get("/api/v1/drivers/driver/profile/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["availability_status"], "offline")

        response = api.patch("/api/v1/drivers/driver/profile/", {"availability_status": "available"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        driver.refresh_from_db()
        self.assertEqual(driver.availability_status, "available")
        self.assertTrue(AuditLog.objects.filter(action="driver.availability_changed").exists())

        invalid = api.patch(
            "/api/v1/drivers/driver/profile/",
            {"availability_status": "ghost"},
            format="json",
        )
        self.assertEqual(invalid.status_code, 400)

        response = api.post(
            "/api/v1/drivers/location/",
            {"latitude": 8.46, "longitude": -13.23, "accuracy_meters": 12},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)

        response = api.post(
            "/api/v1/drivers/location/",
            {"latitude": 120, "longitude": -13.23},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        listing = api.get("/api/v1/drivers/location/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()["results"]), 1)

        other_api = _api(other_user)
        other_listing = other_api.get("/api/v1/drivers/location/")
        self.assertEqual(len(other_listing.json()["results"]), 0)


class BookingNotificationAuditTests(TestCase):
    def test_booking_creation_records_audit_and_customer_notification(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)

        response = _api(customer_user).post(
            "/api/v1/bookings/",
            {
                "service_type": "ride",
                "pickup_address": "Tower Road",
                "destination_address": "Central Bank",
                "stops": [{"stop_order": 0, "address_text": "Stop"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        booking = Booking.objects.get()
        self.assertEqual(booking.status, "requested")
        self.assertTrue(Notification.objects.filter(user=customer_user, type="booking.created").exists())
        self.assertTrue(AuditLog.objects.filter(action="booking.created", entity_id=str(booking.id)).exists())

    def test_cancelling_booking_cancels_offered_assignment(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        driver_user = _user("Driver")
        driver = _driver(driver_user)
        booking = _booking(customer)
        assignment = _assignment(booking, driver, status="accepted")

        response = _api(customer_user).post(f"/api/v1/bookings/{booking.id}/cancel/")
        self.assertEqual(response.status_code, 200, response.content)
        booking.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")
        self.assertEqual(assignment.status, "cancelled")
        self.assertTrue(Notification.objects.filter(user=customer_user, type="booking.cancelled").exists())


class FleetIsolationAndAssignmentTests(TestCase):
    def test_fleet_manager_can_manage_own_vehicles_and_assignments(self):
        owner_user = _user("Owner")
        other_user = _user("Other Manager")
        _company(other_user, role="manager")
        driver_user = _user("Driver")
        driver = _driver(driver_user)
        company = _company(owner_user)
        vehicle = _vehicle(company)
        vehicle2 = _vehicle(company, f"V{uuid4().hex[:10]}")

        owner_api = _api(owner_user)
        created = owner_api.post(
            f"/api/v1/fleet/companies/{company.id}/vehicles/add/",
            {"registration_number": "NEW-001", "vehicle_type": "saloon", "make": "Nissan", "status": "pending"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["company"], company.id)

        other_api = _api(other_user)
        forbidden = other_api.post(
            f"/api/v1/fleet/companies/{company.id}/vehicles/add/",
            {"registration_number": "OTHER-001", "vehicle_type": "saloon"},
            format="json",
        )
        self.assertEqual(forbidden.status_code, 403)

        listing = owner_api.get(f"/api/v1/fleet/companies/{company.id}/vehicles/")
        self.assertEqual(listing.status_code, 200)
        self.assertIn("NEW-001", [item["registration_number"] for item in listing.json()])

        update = owner_api.patch(f"/api/v1/fleet/vehicles/{vehicle.id}/", {"status": "maintenance"}, format="json")
        self.assertEqual(update.status_code, 200, update.content)
        vehicle.refresh_from_db()
        self.assertEqual(vehicle.status, "maintenance")

        assignment = owner_api.post(
            "/api/v1/fleet/assignments/",
            {"driver": driver.id, "vehicle": vehicle.id},
            format="json",
        )
        self.assertEqual(assignment.status_code, 201, assignment.content)

        duplicate = owner_api.post(
            "/api/v1/fleet/assignments/",
            {"driver": driver.id, "vehicle": vehicle2.id},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)

        unassigned = owner_api.post(f"/api/v1/fleet/assignments/{assignment.json()['id']}/unassign/")
        self.assertEqual(unassigned.status_code, 200, unassigned.content)
        assignment_db = DriverVehicleAssignment.objects.get(id=assignment.json()["id"])
        self.assertIsNotNone(assignment_db.unassigned_at)

    def test_customer_cannot_create_fleet_vehicles(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        company = _company(_user("Owner"))

        response = _api(customer_user).post(
            f"/api/v1/fleet/companies/{company.id}/vehicles/add/",
            {"registration_number": "X-1", "vehicle_type": "saloon"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Vehicle.objects.filter(registration_number="X-1").exists())


class FleetWriteRoleTests(TestCase):
    def test_staff_cannot_modify_vehicle_or_unassign_manager_can(self):
        owner_user = _user("Owner")
        staff_user = _user("Staff")
        manager_user = _user("Manager")
        company = _company(owner_user)
        CompanyUser.objects.create(company=company, user=staff_user, company_role="staff")
        CompanyUser.objects.create(company=company, user=manager_user, company_role="manager")
        vehicle = _vehicle(company)
        driver = _driver(_user("Driver"))
        assignment = DriverVehicleAssignment.objects.create(
            driver=driver,
            vehicle=vehicle,
            assigned_by=owner_user,
        )

        staff_api = _api(staff_user)
        forbidden_update = staff_api.patch(
            f"/api/v1/fleet/vehicles/{vehicle.id}/",
            {"status": "maintenance"},
            format="json",
        )
        self.assertEqual(forbidden_update.status_code, 403)
        forbidden_unassign = staff_api.post(f"/api/v1/fleet/assignments/{assignment.id}/unassign/")
        self.assertEqual(forbidden_unassign.status_code, 403)
        self.assertIsNone(assignment.unassigned_at)

        manager_api = _api(manager_user)
        allowed_update = manager_api.patch(
            f"/api/v1/fleet/vehicles/{vehicle.id}/",
            {"status": "maintenance"},
            format="json",
        )
        self.assertEqual(allowed_update.status_code, 200, allowed_update.content)
        allowed_unassign = manager_api.post(f"/api/v1/fleet/assignments/{assignment.id}/unassign/")
        self.assertEqual(allowed_unassign.status_code, 200, allowed_unassign.content)
        assignment.refresh_from_db()
        self.assertIsNotNone(assignment.unassigned_at)


class BookingAssignmentFlowTests(TestCase):
    def test_fleet_assign_driver_driver_accept_and_customer_notified(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer)

        assign = _api(owner_user).post(
            f"/api/v1/bookings/{booking.id}/assign/",
            {"driver_id": driver.id, "vehicle_id": vehicle.id},
            format="json",
        )
        self.assertEqual(assign.status_code, 201, assign.content)
        assignment_id = assign.json()["assignment_id"]
        booking.refresh_from_db()
        self.assertEqual(booking.status, "assigned")
        self.assertTrue(
            Notification.objects.filter(user=driver_user, type="assignment.offered").exists()
        )
        self.assertTrue(
            Notification.objects.filter(user=customer_user, type="booking.assigned").exists()
        )

        accept = _api(driver_user).post(f"/api/v1/drivers/driver/{assignment_id}/accept/")
        self.assertEqual(accept.status_code, 200, accept.content)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "accepted")
        self.assertTrue(
            Notification.objects.filter(user=customer_user, type="booking.accepted").exists()
        )

        duplicate_accept = _api(driver_user).post(f"/api/v1/drivers/driver/{assignment_id}/accept/")
        self.assertEqual(duplicate_accept.status_code, 400)

    def test_customer_cannot_assign_driver(self):
        customer_user = _user("Customer")
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer)

        response = _api(customer_user).post(
            f"/api/v1/bookings/{booking.id}/assign/",
            {"driver_id": driver.id, "vehicle_id": vehicle.id},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(BookingAssignment.objects.exists())


class DeliveryFlowTests(TestCase):
    def _setup(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer, service_type="delivery")
        return owner_user, driver_user, customer_user, driver, booking, company, vehicle

    def test_full_delivery_workflow_with_proof(self):
        owner_user, driver_user, customer_user, driver, booking, company, vehicle = self._setup()
        customer_api = _api(customer_user)

        created = customer_api.post(
            "/api/v1/deliveries/delivery-requests/",
            {
                "booking": booking.id,
                "recipient_name": "Recipient Person",
                "recipient_phone": "+232...",
                "parcel_description": "Documents",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        delivery_id = created.json()["id"]

        assign = _api(owner_user).post(
            f"/api/v1/deliveries/delivery-requests/{delivery_id}/assign/",
            {"driver_id": driver.id, "vehicle_id": vehicle.id},
            format="json",
        )
        self.assertEqual(assign.status_code, 201, assign.content)
        assignment_id = assign.json()["assignment_id"]

        accept = _api(driver_user).post(f"/api/v1/drivers/driver/{assignment_id}/accept/")
        self.assertEqual(accept.status_code, 200, accept.content)

        pickup = _api(driver_user).post(f"/api/v1/deliveries/delivery-requests/{delivery_id}/pickup/")
        self.assertEqual(pickup.status_code, 200, pickup.content)

        in_transit = _api(driver_user).post(f"/api/v1/deliveries/delivery-requests/{delivery_id}/in_transit/")
        self.assertEqual(in_transit.status_code, 200, in_transit.content)

        customer_blocked = customer_api.post(
            f"/api/v1/deliveries/delivery-requests/{delivery_id}/delivered/",
            {"proof_type": "photo", "recipient_name": "Recipient Person"},
            format="json",
        )
        self.assertEqual(customer_blocked.status_code, 403)

        delivered = _api(driver_user).post(
            f"/api/v1/deliveries/delivery-requests/{delivery_id}/delivered/",
            {"proof_type": "photo", "recipient_name": "Recipient Person", "storage_path": "proofs/1.jpg"},
            format="json",
        )
        self.assertEqual(delivered.status_code, 200, delivered.content)
        delivery = DeliveryRequest.objects.get(id=delivery_id)
        booking.refresh_from_db()
        self.assertEqual(delivery.status, "delivered")
        self.assertEqual(booking.status, "completed")
        self.assertEqual(DeliveryProof.objects.filter(delivery_request=delivery).count(), 1)
        self.assertTrue(
            Notification.objects.filter(user=customer_user, type="delivery.delivered").exists()
        )

    def test_customer_cannot_assign_delivery(self):
        owner_user, driver_user, customer_user, driver, booking, company, vehicle = self._setup()
        customer_api = _api(customer_user)
        created = customer_api.post(
            "/api/v1/deliveries/delivery-requests/",
            {"booking": booking.id, "recipient_name": "Recipient Person"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)

        response = customer_api.post(
            f"/api/v1/deliveries/delivery-requests/{created.json()['id']}/assign/",
            {"driver_id": driver.id, "vehicle_id": vehicle.id},
            format="json",
        )
        self.assertEqual(response.status_code, 403)


class CashPaymentTests(TestCase):
    def _setup(self):
        driver_user = _user("Driver")
        customer_user = _user("Customer")
        company = _company(_user("Owner"))
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        customer = _customer(customer_user)
        booking = _booking(customer, status="completed")
        _assignment(booking, driver, vehicle, status="completed")
        return driver_user, customer_user, driver, booking

    def test_driver_settles_cash_idempotently_and_customer_cannot(self):
        driver_user, customer_user, driver, booking = self._setup()
        driver_api = _api(driver_user)
        payload = {"booking_id": booking.id, "amount": "25.00", "idempotency_key": "cash-1"}

        first = driver_api.post("/api/v1/payments/cash/", payload, format="json")
        self.assertEqual(first.status_code, 201, first.content)
        payment = Payment.objects.get(booking=booking)
        self.assertEqual(payment.status, "verified")
        self.assertEqual(PaymentTransaction.objects.filter(payment=payment, transaction_type="charge").count(), 1)

        second = driver_api.post("/api/v1/payments/cash/", payload, format="json")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["id"], payment.id)

        customer_response = _api(customer_user).post("/api/v1/payments/cash/", payload, format="json")
        self.assertEqual(customer_response.status_code, 403)

    def test_customer_can_view_payment_history_and_request_refund(self):
        driver_user, customer_user, driver, booking = self._setup()
        driver_api = _api(driver_user)
        settled = driver_api.post(
            "/api/v1/payments/cash/",
            {"booking_id": booking.id, "amount": "40.00", "idempotency_key": "cash-2"},
            format="json",
        )
        self.assertEqual(settled.status_code, 201, settled.content)
        payment_id = settled.json()["id"]

        history = _api(customer_user).get("/api/v1/payments/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()["results"]), 1)

        refund = _api(customer_user).post(
            "/api/v1/payments/refunds/",
            {"payment_id": payment_id, "amount": "40.00", "reason": "Wrong parcel"},
            format="json",
        )
        self.assertEqual(refund.status_code, 201, refund.content)
        self.assertEqual(Refund.objects.get().status, "requested")

        over_refund = _api(customer_user).post(
            "/api/v1/payments/refunds/",
            {"payment_id": payment_id, "amount": "1.00", "reason": "Again"},
            format="json",
        )
        self.assertEqual(over_refund.status_code, 400)


class CustomerProfileNotificationTripTests(TestCase):
    def test_customer_can_update_profile_and_read_notifications(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        api = _api(customer_user)

        response = api.patch(
            "/api/v1/customers/profile/me/",
            {"preferred_language": "English", "date_of_birth": "1990-01-01"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        customer.refresh_from_db()
        self.assertEqual(str(customer.date_of_birth), "1990-01-01")

        api.post(
            "/api/v1/bookings/",
            {
                "service_type": "ride",
                "pickup_address": "A",
                "destination_address": "B",
            },
            format="json",
        )
        listing = api.get("/api/v1/notifications/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()["results"]), 1)
        notification_id = listing.json()["results"][0]["id"]

        unread = api.get("/api/v1/notifications/unread_count/")
        self.assertEqual(unread.json()["unread_count"], 1)

        marked = api.post(f"/api/v1/notifications/{notification_id}/mark_read/")
        self.assertEqual(marked.status_code, 200)
        self.assertEqual(marked.json()["status"], "read")

        after = api.get("/api/v1/notifications/unread_count/")
        self.assertEqual(after.json()["unread_count"], 0)

    def test_customer_can_cancel_trip_before_start(self):
        customer_user = _user("Customer")
        driver_user = _user("Driver")
        customer = _customer(customer_user)
        driver = _driver(driver_user)
        booking = _booking(customer, status="accepted")
        assignment = _assignment(booking, driver, status="accepted")
        trip = Trip.objects.create(booking=booking, driver=driver, status="not_started")

        response = _api(customer_user).post(f"/api/v1/trips/{trip.id}/cancel/")
        self.assertEqual(response.status_code, 200, response.content)
        trip.refresh_from_db()
        booking.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(trip.status, "cancelled")
        self.assertEqual(booking.status, "cancelled")
        self.assertEqual(assignment.status, "cancelled")
        self.assertTrue(
            Notification.objects.filter(user=customer_user, type="booking.cancelled").exists()
        )


class C2AuthorizationHardeningTests(TestCase):
    def test_pending_customer_cannot_use_protected_endpoints(self):
        customer_user = _user("Pending Customer")
        customer_user.account_status = "pending"
        customer_user.save(update_fields=["account_status"])
        customer = _customer(customer_user)
        booking = _booking(customer)
        api = _api(customer_user)

        self.assertEqual(api.get("/api/v1/customers/profile/me/").status_code, 403)
        self.assertEqual(api.get("/api/v1/customers/addresses/").status_code, 403)
        self.assertEqual(api.get("/api/v1/bookings/").status_code, 403)
        self.assertEqual(api.get("/api/v1/deliveries/delivery-requests/").status_code, 403)
        self.assertEqual(api.post(f"/api/v1/bookings/{booking.id}/cancel/").status_code, 403)

    def test_customer_can_modify_booking_before_dispatch_and_not_after(self):
        customer_user = _user("Customer")
        customer = _customer(customer_user)
        driver_user = _user("Driver")
        driver = _driver(driver_user)
        api = _api(customer_user)

        booking = _booking(customer)
        updated = api.patch(f"/api/v1/bookings/{booking.id}/", {"notes": "Before dispatch"}, format="json")
        self.assertEqual(updated.status_code, 200, updated.content)
        booking.refresh_from_db()
        self.assertEqual(booking.notes, "Before dispatch")

        _assignment(booking, driver, status="offered")
        blocked_patch = api.patch(f"/api/v1/bookings/{booking.id}/", {"notes": "After dispatch"}, format="json")
        self.assertEqual(blocked_patch.status_code, 400)
        blocked_delete = api.delete(f"/api/v1/bookings/{booking.id}/")
        self.assertEqual(blocked_delete.status_code, 400)
        self.assertTrue(Booking.objects.filter(id=booking.id).exists())

        quoted_with_offer = _booking(customer, status="quoted")
        _assignment(quoted_with_offer, driver, status="offered")
        blocked_quoted = api.patch(
            f"/api/v1/bookings/{quoted_with_offer.id}/", {"notes": "Too late"}, format="json"
        )
        self.assertEqual(blocked_quoted.status_code, 400)

        quoted_clean = _booking(customer, status="quoted")
        allowed_quoted = api.patch(
            f"/api/v1/bookings/{quoted_clean.id}/", {"notes": "Still editable"}, format="json"
        )
        self.assertEqual(allowed_quoted.status_code, 200, allowed_quoted.content)
        quoted_clean.refresh_from_db()
        self.assertEqual(quoted_clean.notes, "Still editable")

    def test_profile_detail_uses_pk_and_me_uses_authenticated_profile(self):
        customer_user = _user("Customer")
        other_user = _user("Other Customer")
        customer = _customer(customer_user)
        other_customer = _customer(other_user)
        api = _api(customer_user)

        me = api.get("/api/v1/customers/profile/me/")
        self.assertEqual(me.status_code, 200, me.content)
        self.assertEqual(me.json()["id"], customer.id)

        own = api.get(f"/api/v1/customers/profile/{customer.id}/")
        self.assertEqual(own.status_code, 200, own.content)
        self.assertEqual(own.json()["id"], customer.id)

        other = api.get(f"/api/v1/customers/profile/{other_customer.id}/")
        self.assertEqual(other.status_code, 404)

    def test_fleet_assignment_patch_is_not_allowed(self):
        owner_user = _user("Owner")
        driver_user = _user("Driver")
        company = _company(owner_user)
        vehicle = _vehicle(company)
        driver = _driver(driver_user)
        api = _api(owner_user)

        created = api.post(
            "/api/v1/fleet/assignments/",
            {"driver": driver.id, "vehicle": vehicle.id},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        assignment_id = created.json()["id"]

        response = api.patch(
            f"/api/v1/fleet/assignments/{assignment_id}/",
            {"unassigned_at": None},
            format="json",
        )
        self.assertEqual(response.status_code, 405)

    def test_fleet_me_returns_memberships_for_owner_and_manager(self):
        owner_user = _user("Owner")
        manager_user = _user("Manager")
        company = _company(owner_user)
        CompanyUser.objects.create(company=company, user=manager_user, company_role="manager")

        owner_response = _api(owner_user).get("/api/v1/fleet/me/")
        self.assertEqual(owner_response.status_code, 200, owner_response.content)
        self.assertEqual(len(owner_response.json()), 1)
        self.assertEqual(owner_response.json()[0]["company_role"], "owner")

        manager_response = _api(manager_user).get("/api/v1/fleet/me/")
        self.assertEqual(manager_response.status_code, 200, manager_response.content)
        self.assertEqual(manager_response.json()[0]["company"]["id"], company.id)
        self.assertEqual(manager_response.json()[0]["company_role"], "manager")