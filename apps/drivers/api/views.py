from django.db import transaction
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.audit.services import log_audit
from apps.bookings.models import Booking, BookingAssignment
from apps.common.permissions import IsActiveAccount, IsDriver, IsSupabaseAuthenticated
from apps.drivers.pagination import AssignmentPagination
from apps.drivers.serializers import (
    DriverAssignmentSummarySerializer,
    DriverAvailabilitySerializer,
    DriverLocationCreateSerializer,
    DriverLocationSerializer,
    DriverProfileSerializer,
)
from apps.location_tracking.models import DriverLocationUpdate
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template


class DriverDashboardViewSet(viewsets.ViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsDriver]

    @action(detail=False, methods=["get"])
    def assignments(self, request):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        base_queryset = (
            BookingAssignment.objects.filter(driver=driver_profile)
            .select_related("booking")
        )
        paginator = AssignmentPagination()
        if (
            request.query_params.get("page") is not None
            or request.query_params.get("page_size") is not None
        ):
            queryset = base_queryset.order_by("id")
            page = paginator.paginate_queryset(queryset, request, view=self)
            if page is not None:
                serializer = DriverAssignmentSummarySerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)
        serializer = DriverAssignmentSummarySerializer(base_queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        assignment_ref = (
            BookingAssignment.objects.filter(id=pk, driver=driver_profile)
            .values_list("booking_id", flat=True)
            .first()
        )
        if assignment_ref is None:
            raise NotFound("Assignment not found")

        with transaction.atomic():
            try:
                booking = Booking.objects.select_for_update().get(pk=assignment_ref)
            except Booking.DoesNotExist as exc:
                raise NotFound("Assignment not found") from exc

            assignment = (
                BookingAssignment.objects.select_for_update()
                .filter(id=pk, driver=driver_profile)
                .first()
            )
            if assignment is None:
                raise NotFound("Assignment not found")
            if assignment.status != "offered":
                raise ValidationError("Assignment cannot be accepted in current status")

            assignment.status = "accepted"
            assignment.responded_at = timezone.now()
            assignment.save(update_fields=["status", "responded_at"])
            if booking.status in ("requested", "quoted", "assigned"):
                booking.status = "accepted"
                booking.save(update_fields=["status", "updated_at"])
            log_audit(
                profile,
                "booking_assignment_accepted",
                "booking_assignment",
                assignment.id,
                after={"booking_status": booking.status},
            )
            title, message = render_template("booking.accepted")
            create_notification(booking.customer.user, "booking.accepted", title, message)

        return Response({"id": assignment.id, "status": assignment.status})

    @action(detail=False, methods=["get", "patch"])
    def profile(self, request):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if driver_profile is None:
            raise NotFound("Driver profile not found")

        if request.method == "GET":
            return Response(DriverProfileSerializer(driver_profile).data)

        serializer = DriverAvailabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            previous = driver_profile.availability_status
            driver_profile.availability_status = serializer.validated_data["availability_status"]
            driver_profile.save(update_fields=["availability_status"])
            log_audit(
                profile,
                "driver.availability_changed",
                "driver_profile",
                driver_profile.id,
                before={"availability_status": previous},
                after={"availability_status": driver_profile.availability_status},
            )
        return Response(DriverProfileSerializer(driver_profile).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        with transaction.atomic():
            assignment = (
                BookingAssignment.objects.select_for_update()
                .filter(id=pk, driver=driver_profile)
                .first()
            )
            if assignment is None:
                raise NotFound("Assignment not found")
            if assignment.status != "offered":
                raise ValidationError("Assignment cannot be rejected in current status")

            assignment.status = "declined"
            assignment.responded_at = timezone.now()
            assignment.ended_at = timezone.now()
            assignment.save(update_fields=["status", "responded_at", "ended_at"])

        return Response({"id": assignment.id, "status": assignment.status})


class DriverLocationViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, GenericViewSet):
    serializer_class = DriverLocationSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsDriver]

    def get_queryset(self):
        profile = getattr(self.request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if driver_profile is None:
            return DriverLocationUpdate.objects.none()
        return DriverLocationUpdate.objects.filter(driver=driver_profile).order_by("-captured_at", "-id")

    def create(self, request, *args, **kwargs):
        profile = getattr(request.user, "profile", None)
        driver_profile = getattr(profile, "driver_profile", None)
        if driver_profile is None:
            raise NotFound("Driver profile not found")
        serializer = DriverLocationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        update = DriverLocationUpdate.objects.create(driver=driver_profile, **serializer.validated_data)
        return Response(DriverLocationSerializer(update).data, status=201)