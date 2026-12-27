# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.audit.services import log_audit
from apps.bookings.models import Booking, BookingAssignment
from apps.drivers.models import DriverProfile
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template
from apps.vehicles.models import Vehicle

CANCELLABLE_BOOKING_STATUSES = ("requested", "quoted", "assigned", "accepted")
ASSIGNABLE_BOOKING_STATUSES = ("requested", "quoted")
ACTIVE_ASSIGNMENT_STATUSES = ("accepted", "active")


def cancel_booking_for_customer(customer_profile, booking_id):
    if customer_profile is None:
        raise NotFound("Not found.")

    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .filter(customer=customer_profile, pk=booking_id)
            .first()
        )
        if booking is None:
            raise NotFound("Not found.")
        if booking.status not in CANCELLABLE_BOOKING_STATUSES:
            raise ValidationError("Booking cannot be cancelled in current status")

        previous_status = booking.status
        booking.status = "cancelled"
        BookingAssignment.objects.filter(
            booking=booking, status__in=["offered", "accepted"]
        ).update(status="cancelled", ended_at=timezone.now())
        booking.save(update_fields=["status", "updated_at"])
        log_audit(
            customer_profile.user,
            "booking.cancelled",
            "booking",
            booking.id,
            before={"status": previous_status},
            after={"status": "cancelled"},
        )
        title, message = render_template("booking.cancelled")
        create_notification(booking.customer.user, "booking.cancelled", title, message)

    return booking


def assign_driver_to_booking(actor_profile, booking_id, driver_id, vehicle_id):
    driver = DriverProfile.objects.filter(pk=driver_id).first()
    vehicle = Vehicle.objects.select_related("company").filter(pk=vehicle_id).first()
    if driver is None or vehicle is None:
        raise NotFound("Driver or vehicle not found")

    managed = actor_profile.company_memberships.filter(
        company_id=vehicle.company_id, company_role__in=["owner", "manager"]
    ).exists()
    if not managed:
        raise PermissionDenied("You do not manage this vehicle's organization")

    with transaction.atomic():
        booking = Booking.objects.select_for_update().filter(pk=booking_id).first()
        if booking is None:
            raise NotFound("Booking not found")
        if booking.status not in ASSIGNABLE_BOOKING_STATUSES:
            raise ValidationError("Booking cannot be assigned in current status")
        if BookingAssignment.objects.filter(
            booking=booking, status__in=ACTIVE_ASSIGNMENT_STATUSES
        ).exists():
            raise ValidationError("Booking already has an active driver assignment")
        if BookingAssignment.objects.filter(
            booking=booking, driver=driver, status="offered"
        ).exists():
            raise ValidationError("This driver already has an outstanding offer for this booking")

        assignment = BookingAssignment.objects.create(
            booking=booking,
            driver=driver,
            vehicle=vehicle,
            status="offered",
            assigned_by=actor_profile,
        )
        booking.status = "assigned"
        booking.save(update_fields=["status", "updated_at"])
        log_audit(
            actor_profile,
            "booking.assigned",
            "booking",
            booking.id,
            after={
                "driver": driver.id,
                "vehicle": vehicle.id,
                "assignment": assignment.id,
            },
        )
        title, message = render_template("booking.assigned")
        create_notification(booking.customer.user, "booking.assigned", title, message)
        title, message = render_template("assignment.offered")
        create_notification(driver.user, "assignment.offered", title, message)

    return assignment, booking.status