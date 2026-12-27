from rest_framework import serializers


class DeliveryAssignSerializer(serializers.Serializer):
    driver_id = serializers.IntegerField()
    vehicle_id = serializers.IntegerField()


class DeliveryProofActionSerializer(serializers.Serializer):
    proof_type = serializers.ChoiceField(
        choices=[("photo", "photo"), ("signature", "signature"), ("recipient_code", "recipient_code"), ("other", "other")]
    )
    recipient_name = serializers.CharField(max_length=160)
    storage_path = serializers.CharField(required=False, allow_blank=True, allow_null=True)