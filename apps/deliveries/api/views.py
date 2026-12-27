# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.audit.services import log_audit
from apps.bookings.models import Booking, BookingAssignment
from apps.common.permissions import IsActiveAccount, IsCustomer, IsSupabaseAuthenticated
from apps.deliveries.models import DeliveryItem, DeliveryProof, DeliveryRequest
from apps.deliveries.serializers.actions import DeliveryAssignSerializer, DeliveryProofActionSerializer
from apps.deliveries.serializers.delivery import DeliveryRequestSerializer
from apps.deliveries.serializers.delivery_create import DeliveryRequestCreateSerializer
from apps.drivers.models import DriverProfile
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template
from apps.organizations.services import require_company_member, require_vehicle_manager
from apps.vehicles.models import Vehicle


def _profile(request):
    return getattr(request.user, "profile", None)


def _driver_profile(profile):
    return getattr(profile, "driver_profile", None) if profile else None


def _customer_profile(profile):
    return getattr(profile, "customer_profile", None) if profile else None


def _assignment_for(booking, driver_profile=None, allow_ops=False):
    queryset = BookingAssignment.objects.filter(booking=booking).select_related("vehicle", "driver")
    if driver_profile is not None:
        queryset = queryset.filter(driver=driver_profile)
    if not allow_ops and driver_profile is not None:
        queryset = queryset.filter(status__in=["accepted", "active"])
    return queryset.order_by("-assigned_at", "-id").first()


def _authorize(delivery, profile, *, allow_customer=True, allow_driver=True, allow_ops=True):
    booking = delivery.booking
    is_customer = (
        allow_customer
        and _customer_profile(profile) is not None
        and booking.customer_id == _customer_profile(profile).id
    )
    driver_profile = _driver_profile(profile)
    is_driver = (
        allow_driver
        and driver_profile is not None
        and _assignment_for(booking, driver_profile, allow_ops=False) is not None
    )
    assignment = _assignment_for(booking, allow_ops=True)
    is_ops = False
    if allow_ops and assignment is not None and assignment.vehicle is not None:
        is_ops = require_company_member(profile, assignment.vehicle.company_id, {"owner", "manager"})
    if not (is_customer or is_driver or is_ops):
        raise PermissionDenied("Not allowed to perform this delivery action")
    return is_customer, is_driver, is_ops


class DeliveryRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsCustomer, IsActiveAccount]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile or not hasattr(profile, "customer_profile"):
            return DeliveryRequest.objects.none()
        return (
            DeliveryRequest.objects.filter(booking__customer=profile.customer_profile)
            .select_related("booking")
            .prefetch_related("items", "proof")
        )

    def get_serializer_class(self):
        if self.action == "create":
            return DeliveryRequestCreateSerializer
        return DeliveryRequestSerializer

    def perform_create(self, serializer):
        serializer.save()

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        if instance.status in ("delivered", "failed", "cancelled"):
            raise ValidationError("Delivery cannot be modified in current status")
        return super().update(request, partial=partial, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status != "requested":
            raise ValidationError("Only requested deliveries can be cancelled")
        instance.status = "cancelled"
        instance.save(update_fields=["status"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _delivery_for_action(self, pk, *, allow_customer=True):
        delivery = (
            DeliveryRequest.objects.select_for_update()
            .prefetch_related("booking__assignments")
            .filter(pk=pk)
            .first()
        )
        if delivery is None:
            raise NotFound("Delivery not found")
        _authorize(delivery, _profile(self.request), allow_customer=allow_customer)
        return delivery

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated])
    def assign(self, request, pk=None):
        profile = _profile(request)
        serializer = DeliveryAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        driver = DriverProfile.objects.filter(pk=serializer.validated_data["driver_id"]).first()
        vehicle = Vehicle.objects.select_related("company").filter(
            pk=serializer.validated_data["vehicle_id"]
        ).first()
        if driver is None or vehicle is None:
            raise NotFound("Driver or vehicle not found")
        require_vehicle_manager(profile, vehicle)

        with transaction.atomic():
            delivery = DeliveryRequest.objects.select_for_update().filter(pk=pk).first()
            if delivery is None:
                raise NotFound("Delivery not found")
            if delivery.status != "requested":
                raise ValidationError("Delivery cannot be assigned in current status")
            booking = delivery.booking
            if BookingAssignment.objects.filter(
                booking=booking, status__in=["accepted", "active"]
            ).exists():
                raise ValidationError("Delivery already has an active driver assignment")
            if BookingAssignment.objects.filter(
                booking=booking, driver=driver, status="offered"
            ).exists():
                raise ValidationError("This driver already has an outstanding offer for this delivery")

            assignment = BookingAssignment.objects.create(
                booking=booking,
                driver=driver,
                vehicle=vehicle,
                status="offered",
                assigned_by=profile,
            )
            delivery.status = "assigned"
            delivery.save(update_fields=["status"])
            booking.status = "assigned"
            booking.save(update_fields=["status", "updated_at"])
            log_audit(
                profile,
                "delivery.assigned",
                "delivery_request",
                delivery.id,
                after={"driver": driver.id, "vehicle": vehicle.id, "assignment": assignment.id},
            )
            title, message = render_template("booking.assigned")
            create_notification(booking.customer.user, "booking.assigned", title, message)
            title, message = render_template("assignment.offered")
            create_notification(driver.user, "assignment.offered", title, message)

        return Response(
            {
                "delivery_id": delivery.id,
                "status": delivery.status,
                "assignment_id": assignment.id,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated])
    def pickup(self, request, pk=None):
        delivery = self._delivery_for_action(pk, allow_customer=False)
        driver_profile = _driver_profile(_profile(request))
        assignment = _assignment_for(delivery.booking, driver_profile, allow_ops=True)
        if assignment is None:
            raise PermissionDenied("No active assignment found for this delivery")
        if delivery.status != "assigned":
            raise ValidationError("Delivery must be assigned before pickup")

        with transaction.atomic():
            delivery.status = "picked_up"
            delivery.save(update_fields=["status"])
            delivery.booking.status = "in_progress"
            delivery.booking.save(update_fields=["status", "updated_at"])
            log_audit(
                _profile(request),
                "delivery.picked_up",
                "delivery_request",
                delivery.id,
                after={"assignment": assignment.id},
            )
            title, message = render_template("delivery.picked_up")
            create_notification(delivery.booking.customer.user, "delivery.picked_up", title, message)

        return Response({"id": delivery.id, "status": delivery.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated])
    def in_transit(self, request, pk=None):
        delivery = self._delivery_for_action(pk, allow_customer=False)
        if delivery.status != "picked_up":
            raise ValidationError("Delivery must be picked up before in-transit status")
        with transaction.atomic():
            delivery.status = "in_transit"
            delivery.save(update_fields=["status"])
            log_audit(
                _profile(request),
                "delivery.in_transit",
                "delivery_request",
                delivery.id,
            )
        return Response({"id": delivery.id, "status": delivery.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated])
    def delivered(self, request, pk=None):
        delivery = self._delivery_for_action(pk, allow_customer=False)
        if delivery.status not in ("picked_up", "in_transit"):
            raise ValidationError("Delivery must be picked up before completion")
        driver_profile = _driver_profile(_profile(request))
        assignment = _assignment_for(delivery.booking, driver_profile, allow_ops=True)
        if assignment is None:
            raise PermissionDenied("No active assignment found for this delivery")

        proof_serializer = DeliveryProofActionSerializer(data=request.data)
        proof_serializer.is_valid(raise_exception=True)
        proof_data = proof_serializer.validated_data

        with transaction.atomic():
            DeliveryProof.objects.create(
                delivery_request=delivery,
                proof_type=proof_data["proof_type"],
                storage_path=proof_data.get("storage_path"),
                recipient_name=proof_data["recipient_name"],
                captured_by=driver_profile.user if driver_profile else None,
            )
            delivery.status = "delivered"
            delivery.save(update_fields=["status"])
            delivery.booking.status = "completed"
            delivery.booking.save(update_fields=["status", "updated_at"])
            log_audit(
                _profile(request),
                "delivery.delivered",
                "delivery_request",
                delivery.id,
                after={"proof_type": proof_data["proof_type"]},
            )
            title, message = render_template("delivery.delivered")
            create_notification(delivery.booking.customer.user, "delivery.delivered", title, message)

        return Response({"id": delivery.id, "status": delivery.status})

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated])
    def cancel(self, request, pk=None):
        delivery = self._delivery_for_action(pk)
        if delivery.status in ("delivered", "failed", "cancelled"):
            raise ValidationError("Delivery cannot be cancelled in current status")
        if delivery.status == "picked_up":
            is_ops = _authorize(delivery, _profile(request), allow_driver=False)[2]
            if not is_ops:
                raise ValidationError("Picked-up deliveries can only be cancelled by fleet operations")
        with transaction.atomic():
            delivery.status = "cancelled"
            delivery.save(update_fields=["status"])
            BookingAssignment.objects.filter(
                booking=delivery.booking, status__in=["offered", "accepted"]
            ).update(status="cancelled", ended_at=timezone.now())
            delivery.booking.status = "cancelled"
            delivery.booking.save(update_fields=["status", "updated_at"])
            log_audit(
                _profile(request),
                "delivery.cancelled",
                "delivery_request",
                delivery.id,
            )
            title, message = render_template("booking.cancelled")
            create_notification(delivery.booking.customer.user, "booking.cancelled", title, message)
        return Response({"id": delivery.id, "status": delivery.status})