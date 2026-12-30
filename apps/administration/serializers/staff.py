from rest_framework import serializers

from apps.administration.models import PlatformStaff, PlatformRole


class PlatformStaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformStaff
        fields = ["id", "auth_user_id", "role", "region", "is_active", "approved_by", "created_at", "updated_at"]
        read_only_fields = ["id", "auth_user_id", "approved_by", "created_at", "updated_at"]


class PlatformStaffCreateSerializer(serializers.Serializer):
    auth_user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=PlatformRole.choices, default=PlatformRole.STAFF)
    region = serializers.CharField(required=False, allow_blank=True, default="")
