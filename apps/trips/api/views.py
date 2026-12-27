# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.bookings.models import Booking, BookingAssignment
from apps.audit.services import log_audit
from apps.common.permissions import IsActiveAccount, IsDriver, IsSupabaseAuthenticated
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template
from apps.trips.models import Trip, TripStatusHistory
from apps.trips.serializers import TripSerializer


class TripViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TripSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def _base_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return Trip.objects.none()
        if hasattr(profile, "driver_profile"):
            return Trip.objects.filter(driver=profile.driver_profile)
        if hasattr(profile, "customer_profile"):
            return Trip.objects.filter(booking__customer=profile.customer_profile)
        return Trip.objects.none()

    def get_queryset(self):
        return (
            self._base_queryset()
            .select_related("booking", "driver", "vehicle")
            .prefetch_related("status_history")
            .order_by("-created_at", "-id")
        )

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount, IsDriver])
    def start(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if not driver_profile:
            raise PermissionDenied("Driver is not assigned to this trip")

        trip_ref = (
            self._base_queryset()
            .filter(pk=pk)
            .values("booking_id", "driver_id")
            .first()
        )
        if trip_ref is None:
            raise NotFound("Not found.")
        if trip_ref["driver_id"] != driver_profile.id:
            raise PermissionDenied("Driver is not assigned to this trip")

        with transaction.atomic():
            try:
                booking = Booking.objects.select_for_update().get(pk=trip_ref["booking_id"])
            except Booking.DoesNotExist as exc:
                raise NotFound("Not found.") from exc

            trip = (
                Trip.objects.select_for_update()
                .filter(pk=pk, driver=driver_profile)
                .first()
            )
            if trip is None:
                raise NotFound("Not found.")

            if trip.status != "not_started":
                raise ValidationError("Trip cannot be started in current status")
            if booking.status not in ("assigned", "accepted"):
                raise ValidationError("Booking must be assigned or accepted before starting the trip")

            assignment = (
                BookingAssignment.objects.select_for_update()
                .filter(booking=booking, driver=driver_profile, status="accepted")
                .order_by("-assigned_at")
                .first()
            )
            if not assignment:
                raise ValidationError("No accepted assignment found for this driver and booking")

            old_status = trip.status
            trip.status = "in_progress"
            trip.started_at = timezone.now()
            trip.save(update_fields=["status", "started_at"])
            if assignment.status != "active":
                assignment.status = "active"
                assignment.save(update_fields=["status"])
            TripStatusHistory.objects.create(
                trip=trip,
                old_status=old_status,
                new_status="in_progress",
                changed_by=profile,
            )
            log_audit(
                profile,
                "trip.started",
                "trip",
                trip.id,
                before={"status": old_status},
                after={"status": "in_progress"},
            )

        title, message = render_template("trip.started")
        create_notification(booking.customer.user, "trip.started", title, message)
        create_notification(profile, "trip.started", title, message)

        return Response({"id": trip.id, "status": trip.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount, IsDriver])
    def complete(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if not driver_profile:
            raise PermissionDenied("Driver is not assigned to this trip")

        trip_ref = (
            self._base_queryset()
            .filter(pk=pk)
            .values("booking_id", "driver_id")
            .first()
        )
        if trip_ref is None:
            raise NotFound("Not found.")
        if trip_ref["driver_id"] != driver_profile.id:
            raise PermissionDenied("Driver is not assigned to this trip")

        with transaction.atomic():
            try:
                booking = Booking.objects.select_for_update().get(pk=trip_ref["booking_id"])
            except Booking.DoesNotExist as exc:
                raise NotFound("Not found.") from exc

            trip = (
                Trip.objects.select_for_update()
                .filter(pk=pk, driver=driver_profile)
                .first()
            )
            if trip is None:
                raise NotFound("Not found.")

            if trip.status != "in_progress":
                raise ValidationError("Trip cannot be completed in current status")

            old_status = trip.status
            trip.status = "completed"
            trip.completed_at = timezone.now()
            trip.save(update_fields=["status", "completed_at"])
            TripStatusHistory.objects.create(
                trip=trip,
                old_status=old_status,
                new_status="completed",
                changed_by=profile,
            )
            log_audit(
                profile,
                "trip.completed",
                "trip",
                trip.id,
                before={"status": old_status},
                after={"status": "completed"},
            )

        title, message = render_template("trip.completed")
        create_notification(booking.customer.user, "trip.completed", title, message)
        create_notification(profile, "trip.completed", title, message)

        return Response({"id": trip.id, "status": trip.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount])
    def cancel(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        if profile is None:
            raise PermissionDenied("Authenticated profile required")

        with transaction.atomic():
            trip = (
                Trip.objects.select_for_update()
                .filter(pk=pk)
                .first()
            )
            if trip is None:
                raise NotFound("Trip not found")

            is_driver = (
                hasattr(profile, "driver_profile")
                and profile.driver_profile_id == trip.driver_id
            )
            is_customer = False
            customer_profile = getattr(profile, "customer_profile", None)
            if customer_profile is not None:
                is_customer = trip.booking.customer_id == customer_profile.id
            if not (is_driver or is_customer):
                raise PermissionDenied("Not allowed to cancel this trip")
            if trip.status != "not_started":
                raise ValidationError("Trip can only be cancelled before it starts")

            booking = trip.booking
            old_status = trip.status
            trip.status = "cancelled"
            trip.save(update_fields=["status"])
            BookingAssignment.objects.filter(
                booking=booking, status__in=["offered", "accepted"]
            ).update(status="cancelled", ended_at=timezone.now())
            booking.status = "cancelled"
            booking.save(update_fields=["status", "updated_at"])
            TripStatusHistory.objects.create(
                trip=trip,
                old_status=old_status,
                new_status="cancelled",
                changed_by=profile,
            )
            log_audit(
                profile,
                "trip.cancelled",
                "trip",
                trip.id,
                before={"status": old_status},
                after={"status": "cancelled"},
            )

        title, message = render_template("booking.cancelled")
        create_notification(booking.customer.user, "booking.cancelled", title, message)
        create_notification(profile, "booking.cancelled", title, message)

        return Response({"id": trip.id, "status": trip.status})