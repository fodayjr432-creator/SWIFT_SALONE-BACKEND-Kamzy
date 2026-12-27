from django.test import SimpleTestCase
from django.urls import resolve

from apps.bookings.api.views import BookingViewSet
from apps.trips.api.views import TripViewSet


def _view_class(match):
    return getattr(match.func, "cls", None)


class BookingRouteContractTests(SimpleTestCase):
    def test_canonical_and_compatibility_list_routes(self):
        for path in ("/api/v1/bookings/", "/api/v1/bookings/bookings/"):
            self.assertEqual(_view_class(resolve(path)), BookingViewSet)

    def test_canonical_and_compatibility_detail_routes(self):
        for path in ("/api/v1/bookings/123/", "/api/v1/bookings/bookings/123/"):
            self.assertEqual(_view_class(resolve(path)), BookingViewSet)

    def test_canonical_and_compatibility_cancel_routes(self):
        for path in ("/api/v1/bookings/123/cancel/", "/api/v1/bookings/bookings/123/cancel/"):
            self.assertEqual(_view_class(resolve(path)), BookingViewSet)


class TripRouteContractTests(SimpleTestCase):
    def test_canonical_and_compatibility_list_routes(self):
        for path in ("/api/v1/trips/", "/api/v1/trips/trips/"):
            self.assertEqual(_view_class(resolve(path)), TripViewSet)

    def test_canonical_and_compatibility_detail_routes(self):
        for path in ("/api/v1/trips/123/", "/api/v1/trips/trips/123/"):
            self.assertEqual(_view_class(resolve(path)), TripViewSet)

    def test_canonical_and_compatibility_action_routes(self):
        for action in ("start", "complete"):
            for path in (
                f"/api/v1/trips/123/{action}/",
                f"/api/v1/trips/trips/123/{action}/",
            ):
                self.assertEqual(_view_class(resolve(path)), TripViewSet)