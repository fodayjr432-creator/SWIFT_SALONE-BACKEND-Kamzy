from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.permissions import IsCustomer, IsSupabaseAuthenticated
from apps.customers.models import CustomerAddress, CustomerProfile
from apps.customers.serializers.profile import CustomerAddressSerializer, CustomerProfileSerializer


class CustomerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsSupabaseAuthenticated]
    http_method_names = ["get", "put", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return CustomerProfile.objects.none()
        return CustomerProfile.objects.filter(user=profile)

    def get_object(self):
        queryset = self.get_queryset()
        obj = queryset.first()
        if obj is None:
            from rest_framework.exceptions import NotFound

            raise NotFound("Customer profile not found")
        self.check_object_permissions(self.request, obj)
        return obj


class CustomerAddressViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerAddressSerializer
    permission_classes = [IsSupabaseAuthenticated, IsCustomer]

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
