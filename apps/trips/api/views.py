from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone

from apps.common.permissions import IsActiveAccount, IsDriver, IsSupabaseAuthenticated
from apps.trips.models import Trip, TripStatusHistory


class TripViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return Trip.objects.none()
        if hasattr(profile, "driver_profile"):
            return Trip.objects.filter(driver=profile.driver_profile)
        if hasattr(profile, "customer_profile"):
            return Trip.objects.filter(booking__customer=profile.customer_profile)
        return Trip.objects.none()

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount, IsDriver])
    def start(self, request, pk=None):
        trip = self.get_object()
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if not driver_profile or trip.driver_id != driver_profile.id:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Driver is not assigned to this trip")
        if trip.status != "not_started":
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Trip cannot be started in current status")
        booking = trip.booking
        if booking.status not in ("assigned", "accepted"):
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Booking must be assigned or accepted before starting the trip")
        assignment = (
            booking.assignments.filter(driver=driver_profile, status="accepted")
            .order_by("-assigned_at")
            .first()
        )
        if not assignment:
            from rest_framework.exceptions import ValidationError

            raise ValidationError("No accepted assignment found for this driver and booking")
        old_status = trip.status
        trip.status = "in_progress"
        trip.started_at = timezone.now()
        trip.save(update_fields=["status", "started_at"])
        if assignment.status != "active":
            assignment.status = "active"
            assignment.save(update_fields=["status"])
        TripStatusHistory.objects.create(trip=trip, old_status=old_status, new_status="in_progress", changed_by=profile)
        return Response({"id": trip.id, "status": trip.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount, IsDriver])
    def complete(self, request, pk=None):
        trip = self.get_object()
        if trip.status != "in_progress":
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Trip cannot be completed in current status")
        old_status = trip.status
        trip.status = "completed"
        trip.completed_at = timezone.now()
        trip.save(update_fields=["status", "completed_at"])
        profile = getattr(request.user, "profile", None)
        TripStatusHistory.objects.create(trip=trip, old_status=old_status, new_status="completed", changed_by=profile)
        return Response({"id": trip.id, "status": trip.status})
