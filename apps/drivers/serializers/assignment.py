from rest_framework import serializers

from apps.bookings.models import BookingAssignment


class DriverAssignmentSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingAssignment
        fields = ["id", "booking_id", "status", "assigned_at", "responded_at"]