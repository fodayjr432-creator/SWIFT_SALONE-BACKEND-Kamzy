from rest_framework import serializers

from apps.deliveries.models import DeliveryRequest


class DeliveryRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryRequest
        fields = [
            "id",
            "booking",
            "sender_name",
            "sender_phone",
            "recipient_name",
            "recipient_phone",
            "parcel_description",
            "parcel_value",
            "delivery_fee",
        ]
        read_only_fields = ["id", "status", "created_at"]

    def validate_booking(self, value):
        request = self.context.get("request")
        profile = getattr(getattr(request, "user", None), "profile", None)
        customer_profile = getattr(profile, "customer_profile", None)
        if not customer_profile:
            raise serializers.ValidationError("Customer profile required")
        if value.customer_id != customer_profile.id:
            raise serializers.ValidationError("Booking does not belong to the authenticated customer")
        return value
