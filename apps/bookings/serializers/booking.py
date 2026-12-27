from rest_framework import serializers

from apps.bookings.models import Booking, BookingAssignment, BookingStop


class BookingStopSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingStop
        fields = [
            "id",
            "booking",
            "stop_order",
            "address_text",
            "latitude",
            "longitude",
            "instructions",
        ]
        read_only_fields = ["id", "booking"]


class BookingAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingAssignment
        fields = [
            "id",
            "booking",
            "driver",
            "vehicle",
            "status",
            "assigned_at",
            "responded_at",
            "ended_at",
        ]
        read_only_fields = ["id", "assigned_at"]


class BookingSerializer(serializers.ModelSerializer):
    stops = BookingStopSerializer(many=True, read_only=True)
    assignments = BookingAssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_reference",
            "customer",
            "service_type",
            "pickup_address",
            "pickup_latitude",
            "pickup_longitude",
            "destination_address",
            "destination_latitude",
            "destination_longitude",
            "scheduled_for",
            "status",
            "estimated_fare",
            "final_fare",
            "currency",
            "notes",
            "created_at",
            "updated_at",
            "stops",
            "assignments",
        ]
        read_only_fields = [
            "id",
            "booking_reference",
            "customer",
            "status",
            "estimated_fare",
            "final_fare",
            "currency",
            "created_at",
            "updated_at",
        ]


class BookingCreateSerializer(serializers.Serializer):
    service_type = serializers.ChoiceField(choices=["ride", "delivery", "ticketed_journey"])
    pickup_address = serializers.CharField()
    pickup_latitude = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    pickup_longitude = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    destination_address = serializers.CharField()
    destination_latitude = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    destination_longitude = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    scheduled_for = serializers.DateTimeField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    stops = BookingStopSerializer(many=True, required=False)
