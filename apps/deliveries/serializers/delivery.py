from rest_framework import serializers

from apps.deliveries.models import DeliveryItem, DeliveryProof, DeliveryRequest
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


class DeliveryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryItem
        fields = [
            "id",
            "delivery_request",
            "description",
            "quantity",
            "weight_kg",
            "declared_value",
            "currency",
        ]
        read_only_fields = ["id"]


class DeliveryProofSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryProof
        fields = [
            "id",
            "delivery_request",
            "proof_type",
            "file_path",
            "notes",
            "submitted_by",
            "submitted_at",
        ]
        read_only_fields = ["id", "submitted_at"]


class DeliveryRequestSerializer(serializers.ModelSerializer):
    items = DeliveryItemSerializer(many=True, read_only=True)
    proof = DeliveryProofSerializer(many=True, read_only=True)

    class Meta:
        model = DeliveryRequest
        fields = [
            "id",
            "booking",
            "recipient_name",
            "recipient_phone",
            "recipient_address",
            "recipient_latitude",
            "recipient_longitude",
            "instructions",
            "status",
            "delivered_at",
            "items",
            "proof",
        ]
        read_only_fields = ["id"]
