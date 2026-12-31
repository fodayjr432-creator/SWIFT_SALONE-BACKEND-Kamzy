from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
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

from apps.administration.models import PlatformStaff, AdminAuditLog, AccountStatus
from apps.administration.serializers.staff import PlatformStaffSerializer, PlatformStaffCreateSerializer
from apps.administration.permissions import IsPlatformStaff, IsExecutive


class AdminDashboardView:
    pass


from rest_framework.views import APIView


class AdminDashboardAPIView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]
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
