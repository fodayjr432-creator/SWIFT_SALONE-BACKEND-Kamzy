# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
import uuid
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle

from apps.audit.services import log_audit
from apps.bookings.models import Booking, BookingAssignment
from apps.common.permissions import IsActiveAccount, IsSupabaseAuthenticated
from apps.common.throttling import FinanceWriteUserRateThrottle
from apps.drivers.models import DriverProfile
from apps.notifications.services import create_notification
from apps.notifications.templates import render_template
from apps.organizations.services import require_company_member
from apps.payments.models import Payment, PaymentMethod, PaymentTransaction, Refund


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "payment_reference",
            "booking",
            "user",
            "payment_method",
            "amount",
            "currency",
            "status",
            "idempotency_key",
            "provider_reference",
            "verified_at",
            "created_at",
        ]
        read_only_fields = fields


class CashSettlementSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, min_value=Decimal("0.01")
    )
    idempotency_key = serializers.CharField(max_length=160)
    provider_reference = serializers.CharField(required=False, allow_blank=True, default="")


class RefundRequestSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    reason = serializers.CharField(max_length=1000)


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = [
            "id",
            "method_type",
            "provider_name",
            "provider_reference",
            "is_default",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        profile = getattr(self.request.user, "profile", None)
        if profile is None:
            return Payment.objects.none()
        return Payment.objects.filter(user=profile).select_related("booking", "payment_method").order_by("-created_at", "-id")


class PaymentMethodViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentMethodSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        profile = getattr(self.request.user, "profile", None)
        if profile is None:
            return PaymentMethod.objects.none()
        return PaymentMethod.objects.filter(user=profile).order_by("id")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user.profile)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user.profile)


class CashSettlementView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]
    throttle_classes = [FinanceWriteUserRateThrottle]

    def post(self, request):
        serializer = CashSettlementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        profile = request.user.profile

        booking = (
            Booking.objects.select_for_update()
            .prefetch_related("assignments")
            .filter(pk=data["booking_id"])
            .first()
        )
        if booking is None:
            raise NotFound("Booking not found")
        if booking.status != "completed":
            raise ValidationError("Booking must be completed before cash settlement")

        assignment = (
            BookingAssignment.objects.filter(booking=booking, status__in=["accepted", "active", "completed"])
            .select_related("vehicle", "driver")
            .order_by("-assigned_at", "-id")
            .first()
        )
        driver_profile = getattr(profile, "driver_profile", None)
        is_driver = assignment is not None and driver_profile is not None and assignment.driver_id == driver_profile.id
        is_ops = False
        if assignment is not None and assignment.vehicle is not None:
            is_ops = require_company_member(profile, assignment.vehicle.company_id, {"owner", "manager"})
        if not (is_driver or is_ops):
            raise PermissionDenied("Not allowed to settle this booking")

        existing = Payment.objects.filter(idempotency_key=data["idempotency_key"]).first()
        if existing is not None:
            if existing.booking_id != booking.id or existing.user_id != booking.customer.user_id:
                raise ValidationError("Idempotency key is already used for a different payment")
            return Response(PaymentSerializer(existing).data)

        if Payment.objects.filter(booking=booking, status__in=["verified", "partially_refunded", "refunded"]).exists():
            raise ValidationError("Booking already has a settled payment")

        amount = data.get("amount") or booking.final_fare or booking.estimated_fare
        if amount is None:
            raise ValidationError("Amount is required when the booking has no fare estimate")
        if amount <= 0:
            raise ValidationError("Amount must be greater than zero")

        with transaction.atomic():
            payment = Payment.objects.create(
                payment_reference=uuid.uuid4(),
                booking=booking,
                user=booking.customer.user,
                payment_method=None,
                amount=amount,
                currency=booking.currency,
                status="verified",
                idempotency_key=data["idempotency_key"],
                provider_reference=data.get("provider_reference") or None,
                verified_at=timezone.now(),
            )
            PaymentTransaction.objects.create(
                payment=payment,
                transaction_type="charge",
                amount=amount,
                status="completed",
                details={"method": "cash", "booking_id": booking.id},
            )
            log_audit(
                profile,
                "payment.cash_verified",
                "payment",
                payment.id,
                after={"booking": booking.id, "amount": str(amount), "method": "cash"},
            )
            title, message = render_template("payment.verified")
            create_notification(booking.customer.user, "payment.verified", title, message)

        return Response(PaymentSerializer(payment).data, status=201)


class RefundRequestView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]
    throttle_classes = [FinanceWriteUserRateThrottle]

    def post(self, request):
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        profile = request.user.profile

        payment = Payment.objects.select_for_update().select_related("booking", "user").filter(
            pk=data["payment_id"]
        ).first()
        if payment is None:
            raise NotFound("Payment not found")

        is_customer = payment.user_id == profile.id
        assignment = (
            BookingAssignment.objects.filter(booking=payment.booking, status__in=["accepted", "active", "completed"])
            .select_related("vehicle")
            .order_by("-assigned_at", "-id")
            .first()
        )
        is_ops = False
        if assignment is not None and assignment.vehicle is not None:
            is_ops = require_company_member(profile, assignment.vehicle.company_id, {"owner", "manager"})
        if not (is_customer or is_ops):
            raise PermissionDenied("Not allowed to request a refund for this payment")

        already_refunded = sum(
            refund.amount
            for refund in payment.refunds.exclude(status__in=["rejected", "failed"])
        )
        remaining = payment.amount - already_refunded
        if data["amount"] > remaining:
            raise ValidationError("Refund amount exceeds the remaining settled amount")

        with transaction.atomic():
            refund = Refund.objects.create(
                payment=payment,
                amount=data["amount"],
                reason=data["reason"],
                status="requested",
            )
            log_audit(
                profile,
                "payment.refund_requested",
                "refund",
                refund.id,
                after={"payment": payment.id, "amount": str(data["amount"])},
            )

        return Response(
            {"id": refund.id, "status": refund.status, "amount": str(refund.amount)},
            status=201,
        )