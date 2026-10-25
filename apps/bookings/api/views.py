from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.bookings.models import Booking
from apps.bookings.serializers.booking import BookingCreateSerializer, BookingSerializer
from apps.common.permissions import IsActiveAccount, IsCustomer, IsSupabaseAuthenticated
from django.utils import timezone
import uuid


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)
        if not profile:
            return Booking.objects.none()
        if hasattr(profile, "customer_profile"):
            return Booking.objects.filter(customer=profile.customer_profile)
        return Booking.objects.none()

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
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Customer profile required to create bookings")

        data = serializer.validated_data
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
        from apps.bookings.models import BookingStop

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
        output = BookingSerializer(booking)
        return Response(output.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[IsSupabaseAuthenticated, IsCustomer])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.status in ("completed", "cancelled"):
            from rest_framework.exceptions import ValidationError

            raise ValidationError("Booking cannot be cancelled in current status")
        booking.status = "cancelled"
        booking.save(update_fields=["status", "updated_at"] if hasattr(booking, "updated_at") else ["status"])
        serializer = BookingSerializer(booking)
        return Response(serializer.data)
