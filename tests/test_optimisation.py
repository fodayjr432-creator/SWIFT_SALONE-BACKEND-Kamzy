from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.bookings.api.views import BookingViewSet
from apps.deliveries.api.views import DeliveryRequestViewSet
from apps.drivers.pagination import AssignmentPagination
from apps.drivers.serializers import DriverAssignmentSummarySerializer
from apps.trips.api.views import TripViewSet
from apps.trips.serializers import TripSerializer, TripStatusHistorySerializer


class TripSerializerTests(SimpleTestCase):
    def test_trip_serializer_fields(self):
        expected = {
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
        }
        self.assertEqual(set(TripSerializer().fields.keys()), expected)
        self.assertTrue(TripSerializer().fields["id"].read_only)
        self.assertTrue(TripSerializer().fields["created_at"].read_only)

    def test_trip_status_history_serializer_fields(self):
        expected = {
            "id",
            "trip",
            "old_status",
            "new_status",
            "changed_by",
            "notes",
            "changed_at",
        }
        self.assertEqual(set(TripStatusHistorySerializer().fields.keys()), expected)

    def test_trip_viewset_uses_trip_serializer(self):
        self.assertIs(TripViewSet.serializer_class, TripSerializer)

    def test_trip_queryset_prefetches_status_history(self):
        view = TripViewSet()
        view.request = SimpleNamespace(
            user=SimpleNamespace(profile=SimpleNamespace(driver_profile=1))
        )
        queryset = view.get_queryset()
        self.assertIn("status_history", queryset._prefetch_related_lookups)


class DeliveryReexportTests(SimpleTestCase):
    def test_deliveries_module_reexports_trip_serializer(self):
        from apps.deliveries.serializers.delivery import (
            TripSerializer as DeliveriesTripSerializer,
        )

        self.assertIs(DeliveriesTripSerializer, TripSerializer)


class QueryPrefetchTests(SimpleTestCase):
    def test_booking_queryset_prefetches_stops_and_assignments(self):
        view = BookingViewSet()
        view.request = SimpleNamespace(
            user=SimpleNamespace(profile=SimpleNamespace(customer_profile=1))
        )
        queryset = view.get_queryset()
        self.assertIn("stops", queryset._prefetch_related_lookups)
        self.assertIn("assignments", queryset._prefetch_related_lookups)

    def test_delivery_queryset_prefetches_items_and_proof(self):
        view = DeliveryRequestViewSet()
        view.request = SimpleNamespace(
            user=SimpleNamespace(profile=SimpleNamespace(customer_profile=1))
        )
        queryset = view.get_queryset()
        self.assertIn("items", queryset._prefetch_related_lookups)
        self.assertIn("proof", queryset._prefetch_related_lookups)


class DriverAssignmentPaginationTests(SimpleTestCase):
    def test_assignment_summary_serializer_fields(self):
        expected = {"id", "booking_id", "status", "assigned_at", "responded_at"}
        self.assertEqual(set(DriverAssignmentSummarySerializer().fields.keys()), expected)

    def test_assignment_pagination_configuration(self):
        self.assertEqual(AssignmentPagination.page_size, 25)
        self.assertEqual(AssignmentPagination.page_size_query_param, "page_size")
        self.assertEqual(AssignmentPagination.max_page_size, 100)