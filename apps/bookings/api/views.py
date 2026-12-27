# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
import uuid

from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.audit.services import log_audit
from apps.bookings.models import Booking, BookingAssignment, BookingStop
from apps.bookings.serializers.booking import BookingCreateSerializer, BookingSerializer
from apps.bookings.services import assign_driver_to_booking, cancel_booking_for_customer
from apps.common.permissions import IsActiveAccount, IsCustomer, IsSupabaseAuthenticated
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def _customer_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return Booking.objects.none()
        if hasattr(profile, "customer_profile"):
            return Booking.objects.filter(customer=profile.customer_profile)
        return Booking.objects.none()

    def get_queryset(self):
        return (
            self._customer_queryset()
            .select_related("customer")
            .prefetch_related("stops", "assignments")
            .order_by("-created_at", "-id")
        )

    def get_serializer_class(self):
        if self.action == "create":
            return BookingCreateSerializer
        return BookingSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        profile = getattr(user, "profile", None)
        customer_profile = getattr(profile, "customer_profile", None)
        if not customer_profile:
            raise PermissionDenied("Customer profile required to create bookings")

        data = serializer.validated_data
        with transaction.atomic():
            booking = Booking.objects.create(
                booking_reference=uuid.uuid4(),
                customer=customer_profile,
                service_type=data["service_type"],
                pickup_address=data["pickup_address"],
                pickup_latitude=data.get("pickup_latitude"),
                pickup_longitude=data.get("pickup_longitude"),
                destination_address=data["destination_address"],
                destination_latitude=data.get("destination_latitude"),
                destination_longitude=data.get("destination_longitude"),
                scheduled_for=data.get("scheduled_for"),
                status="requested",
                currency="SLE",
                notes=data.get("notes"),
            )

            stops = data.get("stops") or []
            for stop in stops:
                BookingStop.objects.create(
                    booking=booking,
                    stop_order=stop.get("stop_order", 0),
                    address_text=stop["address_text"],
                    latitude=stop.get("latitude"),
                    longitude=stop.get("longitude"),
                    instructions=stop.get("instructions"),
                )

            log_audit(
                user.profile,
                "booking.created",
                "booking",
                booking.id,
                after={
                    "service_type": booking.service_type,
                    "status": booking.status,
                },
            )
            title, message = render_template("booking.created")
            create_notification(booking.customer.user, "booking.created", title, message)

        output = BookingSerializer(booking)
        return Response(output.data, status=status.HTTP_201_CREATED)

    def _ensure_customer_can_modify(self, booking):
        if booking.status not in ("requested", "quoted"):
            raise ValidationError("Booking cannot be modified in current status")
        if BookingAssignment.objects.filter(
            booking=booking, status__in=["offered", "accepted", "active"]
        ).exists():
            raise ValidationError("Booking has an active driver assignment and cannot be modified")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        self._ensure_customer_can_modify(instance)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self._ensure_customer_can_modify(instance)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount, IsCustomer])
    def cancel(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        customer_profile = getattr(profile, "customer_profile", None)
        booking = cancel_booking_for_customer(customer_profile, pk)
        serializer = BookingSerializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsActiveAccount])
    def assign(self, request, pk=None):
        profile = getattr(request.user, "profile", None)
        if profile is None:
            raise PermissionDenied("Authenticated profile required")

        try:
            driver_id = int(request.data.get("driver_id"))
            vehicle_id = int(request.data.get("vehicle_id"))
        except (TypeError, ValueError):
            raise ValidationError("driver_id and vehicle_id are required")

        assignment, booking_status = assign_driver_to_booking(
            profile, pk, driver_id, vehicle_id
        )
        return Response(
            {
                "assignment_id": assignment.id,
                "booking_status": booking_status,
                "driver_id": driver_id,
                "vehicle_id": vehicle_id,
            },
            status=status.HTTP_201_CREATED,
        )