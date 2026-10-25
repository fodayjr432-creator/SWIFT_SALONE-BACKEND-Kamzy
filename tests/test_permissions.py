from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.bookings.serializers.booking import BookingSerializer
from apps.common.permissions import IsDriver
from apps.drivers.models import DriverProfile


class PermissionTests(SimpleTestCase):
    def test_driver_permission_uses_driver_profile_reverse_accessor(self):
        request = SimpleNamespace(
            user=SimpleNamespace(
                is_authenticated=True,
                profile=SimpleNamespace(driver_profile=object()),
            )
        )

        self.assertTrue(IsDriver().has_permission(request, view=None))
        self.assertEqual(
            DriverProfile._meta.get_field("user").remote_field.related_name,
            "driver_profile",
        )

    def test_booking_fares_and_currency_are_read_only(self):
        serializer = BookingSerializer()

        self.assertTrue(serializer.fields["estimated_fare"].read_only)
        self.assertTrue(serializer.fields["final_fare"].read_only)
        self.assertTrue(serializer.fields["currency"].read_only)
