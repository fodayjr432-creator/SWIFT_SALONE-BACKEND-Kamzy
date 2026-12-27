from rest_framework import serializers

from apps.accounts.models import UserProfile
from apps.customers.models import CustomerAddress, CustomerProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "id",
            "auth_user_id",
            "public_id",
            "email",
            "phone",
            "full_name",
            "account_status",
            "email_verified_at",
            "phone_verified_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = [
            "id",
            "customer",
            "label",
            "address_text",
            "latitude",
            "longitude",
            "is_default",
            "created_at",
        ]
        read_only_fields = ["id", "customer", "created_at"]


class CustomerProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["date_of_birth", "profile_photo_path", "preferred_language"]


class CustomerProfileSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)
    addresses = CustomerAddressSerializer(many=True, read_only=True)

    class Meta:
        model = CustomerProfile
        fields = [
            "id",
            "user",
            "date_of_birth",
            "profile_photo_path",
            "preferred_language",
            "created_at",
            "updated_at",
            "addresses",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]
