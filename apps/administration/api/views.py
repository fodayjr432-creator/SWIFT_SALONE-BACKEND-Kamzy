from django.utils import timezone
from django.db.models import Count, Q, Sum
from uuid import UUID
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle

from apps.common.permissions import IsSupabaseAuthenticated, IsActiveAccount
from apps.common.throttling import StaffWriteUserRateThrottle
from apps.accounts.models import UserProfile
from apps.customers.models import CustomerProfile
from apps.drivers.models import DriverProfile
from apps.vehicles.models import Vehicle
from apps.bookings.models import Booking
from apps.trips.models import Trip
from apps.deliveries.models import DeliveryRequest as Delivery
from apps.payments.models import Payment

from apps.administration.models import PlatformStaff, AdminAuditLog, AccountStatus
from apps.administration.serializers.staff import PlatformStaffSerializer, PlatformStaffCreateSerializer
from apps.administration.permissions import IsPlatformStaff, IsExecutive


class AdminDashboardView:
    pass


from rest_framework.views import APIView


class AdminDashboardAPIView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsExecutive]
    throttle_classes = [StaffWriteUserRateThrottle]

    def get(self, request):
        data = {
            "customers": CustomerProfile.objects.count(),
            "drivers": DriverProfile.objects.count(),
            "vehicles": Vehicle.objects.count(),
            "bookings": Booking.objects.count(),
            "trips": Trip.objects.count(),
            "deliveries": Delivery.objects.count(),
            "users": UserProfile.objects.count(),
            "platform_staff": PlatformStaff.objects.count(),
        }
        return Response(data, status=status.HTTP_200_OK)


class DashboardOverviewView(APIView):
    """Real operational dashboard metrics for the Administration Portal.

    Returns aggregated counts from the actual database. No fabricated data.
    Permission-aware: only platform staff can access.
    """
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsExecutive]
    throttle_classes = [StaffWriteUserRateThrottle]

    def get(self, request):
        bookings_by_status = dict(
            Booking.objects.values_list("status").annotate(count=Count("id"))
        )
        trips_by_status = dict(
            Trip.objects.values_list("status").annotate(count=Count("id"))
        )
        deliveries_by_status = dict(
            Delivery.objects.values_list("status").annotate(count=Count("id"))
        )
        payments_summary = Payment.objects.aggregate(
            total_amount=Sum("amount"),
            total_count=Count("id"),
            verified_count=Count("id", filter=Q(status="verified")),
        )

        metrics = {
            "customers": CustomerProfile.objects.count(),
            "drivers": DriverProfile.objects.count(),
            "vehicles": Vehicle.objects.count(),
            "bookings": {
                "total": Booking.objects.count(),
                "by_status": bookings_by_status,
            },
            "trips": {
                "total": Trip.objects.count(),
                "by_status": trips_by_status,
            },
            "deliveries": {
                "total": Delivery.objects.count(),
                "by_status": deliveries_by_status,
            },
            "users": UserProfile.objects.count(),
            "platform_staff": PlatformStaff.objects.count(),
            "finance": {
                "total_payments": payments_summary["total_count"] or 0,
                "verified_payments": payments_summary["verified_count"] or 0,
                "total_amount": str(payments_summary["total_amount"] or 0),
            },
        }

        return Response(
            {
                "scope": "national",
                "generated_at": timezone.now().isoformat(),
                "metrics": metrics,
                "regions": [],
            },
            status=status.HTTP_200_OK,
        )


from rest_framework.pagination import PageNumberPagination


class AuditActivityPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class AuditActivityView(APIView):
    """Paginated audit activity feed for platform administrators.

    Returns AdminAuditLog entries. Only platform staff can access.
    Supports filtering by action, target_type and actor_id.
    """
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount, IsExecutive]
    throttle_classes = [StaffWriteUserRateThrottle]
    pagination_class = AuditActivityPagination

    def get(self, request):
        queryset = AdminAuditLog.objects.all().order_by("-created_at")

        action_filter = request.query_params.get("action")
        if action_filter:
            queryset = queryset.filter(action__icontains=action_filter)

        target_type_filter = request.query_params.get("target_type")
        if target_type_filter:
            queryset = queryset.filter(target_type__icontains=target_type_filter)

        actor_filter = request.query_params.get("actor_id")
        if actor_filter:
            try:
                actor_uuid = UUID(str(actor_filter).strip())
            except (TypeError, ValueError, AttributeError):
                return Response(
                    {"detail": "Invalid actor_id", "error": {"code": "VALIDATION_ERROR"}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(actor_id=actor_uuid)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        if page is not None:
            data = [
                {
                    "id": entry.id,
                    "actor_id": str(entry.actor_id) if entry.actor_id else None,
                    "action": entry.action,
                    "target_type": entry.target_type,
                    "target_id": entry.target_id,
                    "previous_state": entry.previous_state,
                    "new_state": entry.new_state,
                    "reason": entry.reason,
                    "created_at": entry.created_at.isoformat() if entry.created_at else None,
                }
                for entry in page
            ]
            return paginator.get_paginated_response(data)

        data = [
            {
                "id": entry.id,
                "actor_id": str(entry.actor_id) if entry.actor_id else None,
                "action": entry.action,
                "target_type": entry.target_type,
                "target_id": entry.target_id,
                "previous_state": entry.previous_state,
                "new_state": entry.new_state,
                "reason": entry.reason,
                "created_at": entry.created_at.isoformat() if entry.created_at else None,
            }
            for entry in queryset
        ]
        return Response(data, status=status.HTTP_200_OK)


class PlatformStaffViewSet(viewsets.ModelViewSet):
    queryset = PlatformStaff.objects.all().order_by("-created_at")
    serializer_class = PlatformStaffSerializer
    permission_classes = [IsPlatformStaff]
    throttle_classes = [StaffWriteUserRateThrottle]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsExecutive()]
        return [IsPlatformStaff()]

    def create(self, request, *args, **kwargs):
        serializer = PlatformStaffCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        obj = PlatformStaff.objects.create(**data)
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.create", target_type="PlatformStaff", target_id=str(obj.id))
        return Response(PlatformStaffSerializer(obj).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        obj = self.get_object()
        if obj.account_status != AccountStatus.PENDING:
            return Response({"detail": "Invalid state"}, status=status.HTTP_400_BAD_REQUEST)
        prev = obj.account_status
        obj.account_status = AccountStatus.APPROVED
        obj.approved_by = getattr(request.user, "id", None)
        obj.save(update_fields=["account_status", "approved_by", "updated_at"])
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.approve", target_type="PlatformStaff", target_id=str(obj.id), previous_state=prev, new_state=obj.account_status)
        return Response(PlatformStaffSerializer(obj).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        obj = self.get_object()
        prev = obj.account_status
        obj.account_status = AccountStatus.REJECTED
        obj.save(update_fields=["account_status", "updated_at"])
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.reject", target_type="PlatformStaff", target_id=str(obj.id), previous_state=prev, new_state=obj.account_status)
        return Response(PlatformStaffSerializer(obj).data)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        obj = self.get_object()
        if obj.account_status not in (AccountStatus.APPROVED, AccountStatus.SUSPENDED):
            return Response({"detail": "Invalid state"}, status=status.HTTP_400_BAD_REQUEST)
        prev = obj.account_status
        obj.account_status = AccountStatus.ACTIVE
        obj.is_active = True
        obj.save(update_fields=["account_status", "is_active", "updated_at"])
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.activate", target_type="PlatformStaff", target_id=str(obj.id), previous_state=prev, new_state=obj.account_status)
        return Response(PlatformStaffSerializer(obj).data)

    @action(detail=True, methods=["post"])
    def suspend(self, request, pk=None):
        obj = self.get_object()
        prev = obj.account_status
        obj.account_status = AccountStatus.SUSPENDED
        obj.is_active = False
        obj.save(update_fields=["account_status", "is_active", "updated_at"])
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.suspend", target_type="PlatformStaff", target_id=str(obj.id), previous_state=prev, new_state=obj.account_status)
        return Response(PlatformStaffSerializer(obj).data)

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        obj = self.get_object()
        prev = obj.account_status
        obj.account_status = AccountStatus.DEACTIVATED
        obj.is_active = False
        obj.save(update_fields=["account_status", "is_active", "updated_at"])
        AdminAuditLog.objects.create(actor_id=getattr(request.user, "id", None), action="staff.deactivate", target_type="PlatformStaff", target_id=str(obj.id), previous_state=prev, new_state=obj.account_status)
        return Response(PlatformStaffSerializer(obj).data)
