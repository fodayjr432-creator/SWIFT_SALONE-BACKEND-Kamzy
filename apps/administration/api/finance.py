from django.db import transaction
from django.db.models import Count, Q, Sum

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle

from apps.common.permissions import IsSupabaseAuthenticated, IsActiveAccount
from apps.common.throttling import FinanceWriteUserRateThrottle
from apps.payments.models import Payment, Refund, PaymentTransaction
from apps.administration.models import AdminAuditLog, IdempotencyKey
from apps.administration.permissions import IsPlatformStaff


class CanViewFinance(IsPlatformStaff):
    def has_permission(self, request, view):
        staff = None
        from apps.administration.permissions import get_platform_staff
        staff = get_platform_staff(request)
        return bool(staff and staff.role in ("executive", "central", "finance"))


class CanApproveFinance(CanViewFinance):
    def has_permission(self, request, view):
        staff = None
        from apps.administration.permissions import get_platform_staff
        staff = get_platform_staff(request)
        return bool(staff and staff.role in ("executive", "finance"))


class FinanceSummaryView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, CanViewFinance]
    throttle_classes = [FinanceWriteUserRateThrottle]

    def get(self, request):
        data = {
            "total_payments": Payment.objects.count(),
            "pending_payments": Payment.objects.filter(status="pending").count(),
            "verified_payments": Payment.objects.filter(status="verified").count(),
            "failed_payments": Payment.objects.filter(status="failed").count(),
            "total_refunds": Refund.objects.count(),
            "pending_refunds": Refund.objects.filter(status="requested").count(),
            "completed_refunds": Refund.objects.filter(status="completed").count(),
            "refund_amount_total": str(Refund.objects.aggregate(s=Sum("amount"))["s"] or 0),
        }
        return Response(data, status=status.HTTP_200_OK)


class RefundViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Refund.objects.all().order_by("-created_at")
    permission_classes = [CanViewFinance]
    throttle_classes = [FinanceWriteUserRateThrottle]

    def get_permissions(self):
        if self.action in ("approve", "reject"):
            return [CanApproveFinance()]
        return [CanViewFinance()]

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        idempotency_key = request.headers.get("Idempotency-Key", "").strip()
        if not idempotency_key:
            return Response({"detail": "Idempotency-Key header required"}, status=status.HTTP_400_BAD_REQUEST)
        fingerprint = f"refund:{pk}:approve"
        with transaction.atomic():
            try:
                record = IdempotencyKey.objects.select_for_update().get(key=idempotency_key, scope="refund.approve")
            except IdempotencyKey.DoesNotExist:
                record = None
            if record is not None:
                if record.request_hash != fingerprint:
                    return Response({"detail": "Idempotency key reused with different request"}, status=status.HTTP_409_CONFLICT)
                refund = Refund.objects.get(pk=pk)
                return Response({"id": refund.id, "status": refund.status})
            IdempotencyKey.objects.create(key=idempotency_key, scope="refund.approve", request_hash=fingerprint)
            refund = Refund.objects.select_for_update().get(pk=pk)
            if refund.status != "requested":
                return Response({"detail": "Invalid state"}, status=status.HTTP_409_CONFLICT)
            requester = refund.payment.user_id
            if str(requester) == str(getattr(request.user, "id", None)):
                return Response({"detail": "Self-approval not permitted"}, status=status.HTTP_403_FORBIDDEN)
            prev = refund.status
            refund.status = "approved"
            refund.save(update_fields=["status"])
            AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="refund.approve", target_type="Refund", target_id=str(refund.id), previous_state=prev, new_state=refund.status)
        return Response({"id": refund.id, "status": refund.status})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        idempotency_key = request.headers.get("Idempotency-Key", "").strip()
        if not idempotency_key:
            return Response({"detail": "Idempotency-Key header required"}, status=status.HTTP_400_BAD_REQUEST)
        fingerprint = f"refund:{pk}:reject"
        with transaction.atomic():
            try:
                record = IdempotencyKey.objects.select_for_update().get(key=idempotency_key, scope="refund.reject")
            except IdempotencyKey.DoesNotExist:
                record = None
            if record is not None:
                if record.request_hash != fingerprint:
                    return Response({"detail": "Idempotency key reused with different request"}, status=status.HTTP_409_CONFLICT)
                refund = Refund.objects.get(pk=pk)
                return Response({"id": refund.id, "status": refund.status})
            IdempotencyKey.objects.create(key=idempotency_key, scope="refund.reject", request_hash=fingerprint)
            refund = Refund.objects.select_for_update().get(pk=pk)
            if refund.status != "requested":
                return Response({"detail": "Invalid state"}, status=status.HTTP_409_CONFLICT)
            prev = refund.status
            refund.status = "rejected"
            refund.save(update_fields=["status"])
            AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="refund.reject", target_type="Refund", target_id=str(refund.id), previous_state=prev, new_state=refund.status)
        return Response({"id": refund.id, "status": refund.status})
