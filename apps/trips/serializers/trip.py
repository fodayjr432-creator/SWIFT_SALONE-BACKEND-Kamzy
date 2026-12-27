from rest_framework import serializers

from apps.trips.models import Trip, TripStatusHistory


class TripStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TripStatusHistory
        fields = [
            "id",
            "trip",
            "old_status",
            "new_status",
            "changed_by",
            "notes",
            "changed_at",
        ]
        read_only_fields = ["id", "changed_at"]


class TripSerializer(serializers.ModelSerializer):
    status_history = TripStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Trip
        fields = [
            "id",
            "booking",
            "driver",
            "vehicle",
            "status",
            "started_at",
            "completed_at",
            "start_odometer",
            "end_odometer",
            "created_at",
            "status_history",
        ]
        read_only_fields = ["id", "created_at"]