from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from apps.bookings.models import Booking, BookingAssignment
from apps.common.permissions import IsActiveAccount, IsDriver, IsSupabaseAuthenticated
from apps.drivers.models import DriverProfile
from apps.trips.models import Trip, TripStatusHistory


class DriverDashboardViewSet(viewsets.ViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsDriver]

    @action(detail=False, methods=["get"])
    def assignments(self, request):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        assignments = BookingAssignment.objects.filter(driver=driver_profile).select_related("booking")
        data = []
        for assignment in assignments:
            data.append(
                {
                    "id": assignment.id,
                    "booking_id": assignment.booking_id,
                    "status": assignment.status,
                    "assigned_at": assignment.assigned_at,
                    "responded_at": assignment.responded_at,
                }
            )
        return Response(data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        assignment = BookingAssignment.objects.filter(id=pk, driver=driver_profile).first()
        if not assignment:
            from rest_framework.exceptions import NotFound

            raise NotFound("Assignment not found")
        if assignment.status != "offered":
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Assignment cannot be accepted in current status")
        assignment.status = "accepted"
        assignment.responded_at = timezone.now()
        assignment.save(update_fields=["status", "responded_at"])
        booking = assignment.booking
        if booking.status in ("requested", "quoted"):
            booking.status = "accepted"
            booking.save(update_fields=["status", "updated_at"] if hasattr(booking, "updated_at") else ["status"])
        return Response({"id": assignment.id, "status": assignment.status})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        assignment = BookingAssignment.objects.filter(id=pk, driver=driver_profile).first()
        if not assignment:
            from rest_framework.exceptions import NotFound

            raise NotFound("Assignment not found")
        if assignment.status != "offered":
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Assignment cannot be rejected in current status")
        assignment.status = "declined"
        assignment.responded_at = timezone.now()
        assignment.ended_at = timezone.now()
        assignment.save(update_fields=["status", "responded_at", "ended_at"])
        return Response({"id": assignment.id, "status": assignment.status})
