from rest_framework import serializers

from apps.accounts.models import UserProfile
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

    def validate_auth_user_id(self, value):
        """Ensure the Supabase identity exists in UserProfile before linking."""
        if not UserProfile.objects.filter(auth_user_id=value).exists():
            raise serializers.ValidationError("No Supabase user profile exists for this identity.")
        return value

    def validate_role(self, value):
        """Prevent creating additional Platform Executives through this endpoint.
        Only the one-time setup endpoint can create the first executive.
        """
        if value == PlatformRole.EXECUTIVE:
            raise serializers.ValidationError("Platform Executive role cannot be assigned through this endpoint.")
        return value

    def validate(self, attrs):
        """Prevent duplicate PlatformStaff records for the same identity."""
        auth_user_id = attrs.get("auth_user_id")
        if auth_user_id and PlatformStaff.objects.filter(auth_user_id=auth_user_id).exists():
            raise serializers.ValidationError(
                {"auth_user_id": "A PlatformStaff record already exists for this identity."}
            )
        return attrs
