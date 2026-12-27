from rest_framework import serializers

from apps.location_tracking.models import DriverLocationUpdate


class DriverLocationCreateSerializer(serializers.Serializer):
    latitude = serializers.DecimalField(max_digits=10, decimal_places=7)
    longitude = serializers.DecimalField(max_digits=10, decimal_places=7)
    accuracy_meters = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    speed_kmh = serializers.DecimalField(
        max_digits=8, decimal_places=2, required=False, allow_null=True, min_value=0
    )
    heading_degrees = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, allow_null=True, min_value=0, max_value=360
    )

    def validate(self, attrs):
        latitude = attrs["latitude"]
        longitude = attrs["longitude"]
        if not -90 <= latitude <= 90:
            raise serializers.ValidationError("latitude must be between -90 and 90")
        if not -180 <= longitude <= 180:
            raise serializers.ValidationError("longitude must be between -180 and 180")
        return attrs


class DriverLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = DriverLocationUpdate
        fields = [
            "id",
            "latitude",
            "longitude",
            "accuracy_meters",
            "speed_kmh",
            "heading_degrees",
            "captured_at",
        ]
        read_only_fields = fields