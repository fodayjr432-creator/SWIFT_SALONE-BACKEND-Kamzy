from types import SimpleNamespace
from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from apps.bookings.models import Booking
from apps.bookings.serializers.booking import (
    BookingCreateSerializer,
    BookingSerializer,
)
from apps.customers.models import CustomerProfile
from apps.deliveries.models import DeliveryItem, DeliveryProof, DeliveryRequest
from apps.deliveries.serializers.delivery import (
    DeliveryItemSerializer,
    DeliveryProofSerializer,
    DeliveryRequestSerializer,
)
from apps.deliveries.serializers.delivery_create import DeliveryRequestCreateSerializer


class BookingSerializerTests(SimpleTestCase):
    def test_create_serializer_accepts_valid_booking(self):
        serializer = BookingCreateSerializer(
            data={
                "service_type": "ride",
                "pickup_address": "Freetown Central",
                "destination_address": "Bo Junction",
                "pickup_latitude": "8.4660000",
                "pickup_longitude": "-13.2317000",
                "destination_latitude": "7.9660000",
                "destination_longitude": "-13.2317000",
                "notes": "Please call on arrival",
            }
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_create_serializer_rejects_missing_required_fields(self):
        serializer = BookingCreateSerializer(data={})
        self.assertFalse(serializer.is_valid())
        self.assertIn("service_type", serializer.errors)
        self.assertIn("pickup_address", serializer.errors)
        self.assertIn("destination_address", serializer.errors)

    def test_create_serializer_rejects_invalid_service_type(self):
        serializer = BookingCreateSerializer(
            data={
                "service_type": "courier",
                "pickup_address": "A",
                "destination_address": "B",
            }
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("service_type", serializer.errors)

    def test_read_only_fields_are_read_only(self):
        serializer = BookingSerializer()
        for field in [
            "id",
            "booking_reference",
            "customer",
            "status",
            "estimated_fare",
            "final_fare",
            "currency",
            "created_at",
            "updated_at",
        ]:
            self.assertTrue(serializer.fields[field].read_only, field)


class DeliverySerializerMappingTests(SimpleTestCase):
    def test_delivery_item_serializer_fields_match_model(self):
        model_fields = {f.name for f in DeliveryItem._meta.get_fields()}
        serializer_fields = set(DeliveryItemSerializer().fields.keys())
        expected = {"id", "delivery_request", "item_name", "quantity", "weight_kg", "notes"}
        self.assertEqual(serializer_fields, expected)
        self.assertTrue(expected.issubset(model_fields))

    def test_delivery_proof_serializer_fields_match_model(self):
        model_fields = {f.name for f in DeliveryProof._meta.get_fields()}
        serializer_fields = set(DeliveryProofSerializer().fields.keys())
        expected = {
            "id",
            "delivery_request",
            "proof_type",
            "storage_path",
            "recipient_name",
            "captured_by",
            "captured_at",
        }
        self.assertEqual(serializer_fields, expected)
        self.assertTrue(expected.issubset(model_fields))

    def test_delivery_request_serializer_fields_match_model(self):
        model_fields = {f.name for f in DeliveryRequest._meta.get_fields()}
        serializer_fields = set(DeliveryRequestSerializer().fields.keys())
        expected = {
            "id",
            "booking",
            "sender_name",
            "sender_phone",
            "recipient_name",
            "recipient_phone",
            "parcel_description",
            "parcel_value",
            "delivery_fee",
            "status",
            "created_at",
            "items",
            "proof",
        }
        self.assertEqual(serializer_fields, expected)
        self.assertTrue(expected.issubset(model_fields))

    def test_no_serializer_references_removed_fields(self):
        removed = {"description", "file_path", "submitted_by", "submitted_at", "declared_value", "currency"}
        for serializer_class in [
            DeliveryItemSerializer,
            DeliveryProofSerializer,
            DeliveryRequestSerializer,
        ]:
            fields = set(serializer_class().fields.keys())
            self.assertFalse(fields & removed, serializer_class.__name__)


class BookingModelMetaTests(SimpleTestCase):
    def test_booking_db_table_is_schema_qualified(self):
        self.assertEqual(Booking._meta.db_table, "public.bookings")

    def test_booking_is_unmanaged(self):
        self.assertFalse(Booking._meta.managed)


class DeliveryRequestCreateSerializerTests(SimpleTestCase):
    def _make_serializer(self, customer_profile=None):
        request = SimpleNamespace(
            user=SimpleNamespace(profile=SimpleNamespace(customer_profile=customer_profile))
        )
        return DeliveryRequestCreateSerializer(context={"request": request})

    def test_validate_booking_accepts_booking_owned_by_customer(self):
        customer = SimpleNamespace(id=1)
        booking = SimpleNamespace(customer=customer, customer_id=1)
        serializer = self._make_serializer(customer_profile=customer)
        self.assertEqual(serializer.validate_booking(booking), booking)

    def test_validate_booking_rejects_booking_owned_by_another_customer(self):
        customer = SimpleNamespace(id=1)
        other = SimpleNamespace(id=2)
        booking = SimpleNamespace(customer=other, customer_id=2)
        serializer = self._make_serializer(customer_profile=customer)
        with self.assertRaises(ValidationError):
            serializer.validate_booking(booking)

    def test_validate_booking_rejects_missing_customer_profile(self):
        booking = SimpleNamespace(customer_id=1)
        serializer = self._make_serializer(customer_profile=None)
        with self.assertRaises(ValidationError):
            serializer.validate_booking(booking)

