from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.bookings.models import Booking
from apps.common.permissions import IsCustomer, IsSupabaseAuthenticated
from apps.deliveries.models import DeliveryRequest
from apps.deliveries.serializers.delivery import DeliveryRequestSerializer
from apps.deliveries.serializers.delivery_create import DeliveryRequestCreateSerializer


class DeliveryRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSupabaseAuthenticated, IsCustomer]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile or not hasattr(profile, "customer_profile"):
            return DeliveryRequest.objects.none()
        return DeliveryRequest.objects.filter(booking__customer=profile.customer_profile).select_related("booking")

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
        return super().update(request, *args, partial=partial, **kwargs)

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
