# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit
from apps.common.permissions import IsActiveAccount, IsSupabaseAuthenticated
from apps.drivers.models import DriverProfile
from apps.organizations.models import CompanyUser, TransportCompany
from apps.organizations.serializers import (
    CompanyMembershipSerializer,
    DriverSummarySerializer,
    DriverVehicleAssignmentCreateSerializer,
    DriverVehicleAssignmentSerializer,
    TransportCompanySerializer,
    VehicleCreateSerializer,
    VehicleSerializer,
)
from apps.vehicles.models import DriverVehicleAssignment, Vehicle

WRITE_ROLES = {"owner", "manager"}
READ_ROLES = {"owner", "manager", "dispatcher", "staff"}


def _profile(request):
    return getattr(request.user, "profile", None)


def _membership(profile, company_id, roles=None):
    queryset = CompanyUser.objects.filter(company_id=company_id, user=profile)
    if roles is not None:
        queryset = queryset.filter(company_role__in=roles)
    return queryset.first()


def _managed_company_ids(profile, roles=None):
    queryset = CompanyUser.objects.filter(user=profile)
    if roles is not None:
        queryset = queryset.filter(company_role__in=roles)
    return set(queryset.values_list("company_id", flat=True))


class FleetAccountView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get(self, request):
        profile = _profile(request)
        memberships = profile.company_memberships.select_related("company").all()
        return Response(CompanyMembershipSerializer(memberships, many=True).data)


class FleetCompanyViewSet(viewsets.ViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def list(self, request):
        profile = _profile(request)
        memberships = profile.company_memberships.select_related("company").all()
        return Response(CompanyMembershipSerializer(memberships, many=True).data)

    def retrieve(self, request, pk=None):
        profile = _profile(request)
        membership = _membership(profile, pk)
        if membership is None:
            raise NotFound("Company not found")
        return Response(TransportCompanySerializer(membership.company).data)

    def _company(self, pk):
        company = TransportCompany.objects.filter(pk=pk).first()
        if company is None:
            raise NotFound("Company not found")
        return company

    @action(detail=True, methods=["get"])
    def vehicles(self, request, pk=None):
        if _membership(_profile(request), pk, READ_ROLES) is None:
            raise NotFound("Company not found")
        queryset = Vehicle.objects.filter(company_id=pk).order_by("id")
        return Response(VehicleSerializer(queryset, many=True).data)

    @action(detail=True, methods=["post"], url_path="vehicles/add")
    def vehicles_create(self, request, pk=None):
        profile = _profile(request)
        company = self._company(pk)
        if _membership(profile, pk, WRITE_ROLES) is None:
            raise PermissionDenied("Fleet manager or owner access required")
        serializer = VehicleCreateSerializer(data=request.data, context={"company": company})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            vehicle = serializer.save()
            log_audit(
                profile,
                "vehicle.created",
                "vehicle",
                vehicle.id,
                after={"registration_number": vehicle.registration_number, "status": vehicle.status},
            )
        return Response(VehicleSerializer(vehicle).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def drivers(self, request, pk=None):
        if _membership(_profile(request), pk, READ_ROLES) is None:
            raise NotFound("Company not found")
        assignments = (
            DriverVehicleAssignment.objects.filter(
                vehicle__company_id=pk, unassigned_at__isnull=True
            )
            .select_related("driver", "vehicle", "driver__user")
            .order_by("id")
        )
        drivers = {assignment.driver_id: assignment.driver for assignment in assignments}
        return Response(
            DriverSummarySerializer(list(drivers.values()), many=True).data
        )

    @action(detail=True, methods=["get"])
    def assignments(self, request, pk=None):
        if _membership(_profile(request), pk, READ_ROLES) is None:
            raise NotFound("Company not found")
        queryset = (
            DriverVehicleAssignment.objects.filter(vehicle__company_id=pk)
            .select_related("driver", "vehicle", "assigned_by")
            .order_by("-assigned_at", "-id")
        )
        return Response(DriverVehicleAssignmentSerializer(queryset, many=True).data)


class VehicleViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "put", "patch", "head", "options"]
    serializer_class = VehicleSerializer

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed("POST")

    def destroy(self, request, *args, **kwargs):
        raise MethodNotAllowed("DELETE")

    def get_queryset(self):
        profile = _profile(self.request)
        if profile is None:
            return Vehicle.objects.none()
        company_ids = _managed_company_ids(profile)
        return Vehicle.objects.filter(company_id__in=company_ids).order_by("id")

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        vehicle = self.get_object()
        if _membership(_profile(self.request), vehicle.company_id, WRITE_ROLES) is None:
            raise PermissionDenied("Fleet manager or owner access required")
        serializer = self.get_serializer(vehicle, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            vehicle = serializer.save()
            log_audit(
                _profile(request),
                "vehicle.updated",
                "vehicle",
                vehicle.id,
                after={"status": vehicle.status, "registration_number": vehicle.registration_number},
            )
        return Response(VehicleSerializer(vehicle).data)


class DriverVehicleAssignmentViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "head", "options"]
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        profile = _profile(self.request)
        if profile is None:
            return DriverVehicleAssignment.objects.none()
        company_ids = _managed_company_ids(profile)
        return (
            DriverVehicleAssignment.objects.filter(vehicle__company_id__in=company_ids)
            .select_related("driver", "vehicle", "assigned_by")
            .order_by("-assigned_at", "-id")
        )

    def get_serializer_class(self):
        if self.action == "create":
            return DriverVehicleAssignmentCreateSerializer
        return DriverVehicleAssignmentSerializer

    def create(self, request, *args, **kwargs):
        profile = _profile(request)
        vehicle_id = request.data.get("vehicle")
        vehicle = None
        if vehicle_id is not None:
            vehicle = Vehicle.objects.select_related("company").filter(pk=vehicle_id).first()
        if vehicle is None:
            raise ValidationError("A valid vehicle is required")
        if _membership(profile, vehicle.company_id, WRITE_ROLES) is None:
            raise PermissionDenied("Fleet manager or owner access required")

        serializer = self.get_serializer(data=request.data, context={"company": vehicle.company})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            assignment = serializer.save(assigned_by=profile)
            log_audit(
                profile,
                "driver_vehicle_assigned",
                "driver_vehicle_assignment",
                assignment.id,
                after={"driver": assignment.driver_id, "vehicle": assignment.vehicle_id},
            )
        return Response(DriverVehicleAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def unassign(self, request, pk=None):
        profile = _profile(request)
        assignment = self.get_object()
        if _membership(profile, assignment.vehicle.company_id, WRITE_ROLES) is None:
            raise PermissionDenied("Fleet manager or owner access required")
        if assignment.unassigned_at is not None:
            raise ValidationError("Assignment is already closed")
        with transaction.atomic():
            assignment.unassigned_at = timezone.now()
            assignment.save(update_fields=["unassigned_at"])
            log_audit(
                profile,
                "driver_vehicle_unassigned",
                "driver_vehicle_assignment",
                assignment.id,
                before={"unassigned_at": None},
                after={"unassigned_at": assignment.unassigned_at.isoformat()},
            )
        return Response(DriverVehicleAssignmentSerializer(assignment).data)