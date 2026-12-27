from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.common.permissions import IsActiveAccount, IsCustomer, IsSupabaseAuthenticated
from apps.customers.models import CustomerAddress, CustomerProfile
from apps.customers.serializers.profile import (
    CustomerAddressSerializer,
    CustomerProfileSerializer,
    CustomerProfileUpdateSerializer,
)


class CustomerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]
    http_method_names = ["get", "put", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return CustomerProfileUpdateSerializer
        return CustomerProfileSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CustomerProfileSerializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return CustomerProfile.objects.none()
        return CustomerProfile.objects.filter(user=profile)

    def get_object(self):
        queryset = self.get_queryset()
        if self.action == "me":
            obj = queryset.first()
        else:
            obj = queryset.filter(pk=self.kwargs.get("pk")).first()
        if obj is None:
            raise NotFound("Customer profile not found")
        self.check_object_permissions(self.request, obj)
        return obj

    @action(detail=False, methods=["get", "put", "patch"])
    def me(self, request):
        instance = self.get_object()
        if request.method == "GET":
            return Response(CustomerProfileSerializer(instance).data)
        serializer = CustomerProfileUpdateSerializer(instance, data=request.data, partial=request.method == "PATCH")
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CustomerProfileSerializer(instance).data)


class CustomerAddressViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerAddressSerializer
    permission_classes = [IsSupabaseAuthenticated, IsCustomer, IsActiveAccount]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile or not hasattr(profile, "customer_profile"):
            return CustomerAddress.objects.none()
        return CustomerAddress.objects.filter(customer=profile.customer_profile)

    def perform_create(self, serializer):
        user = self.request.user
        profile = getattr(user, "profile", None)
        serializer.save(customer=profile.customer_profile)
