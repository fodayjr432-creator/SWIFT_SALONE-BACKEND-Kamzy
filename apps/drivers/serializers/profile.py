from rest_framework import serializers

from apps.drivers.models import DriverProfile


class DriverProfileSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    user_phone = serializers.CharField(source="user.phone", read_only=True, allow_null=True)
    user_email = serializers.CharField(source="user.email", read_only=True, allow_null=True)

    class Meta:
        model = DriverProfile
        fields = [
            "id",
            "driver_code",
            "verification_status",
            "availability_status",
            "rating",
            "joined_at",
            "verified_at",
            "user_name",
            "user_phone",
            "user_email",
        ]
        read_only_fields = fields


class DriverAvailabilitySerializer(serializers.Serializer):
    availability_status = serializers.ChoiceField(
        choices=[
            ("offline", "offline"),
            ("available", "available"),
            ("busy", "busy"),
            ("on_break", "on_break"),
        ]
    )