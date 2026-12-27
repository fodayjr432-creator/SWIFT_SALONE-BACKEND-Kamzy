from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.bookings.serializers.booking import BookingSerializer
from apps.common.permissions import (
    IsActiveAccount,
    IsAdmin,
    IsBusinessUser,
    IsCustomer,
    IsDriver,
    IsFleetManager,
    IsSupabaseAuthenticated,
)
from apps.drivers.models import DriverProfile


def _make_request(profile=None, account_status="active"):
    user = SimpleNamespace(
        is_authenticated=True,
        profile=profile,
    )
    if profile is not None:
        profile.account_status = account_status
    return SimpleNamespace(user=user)


def _make_profile(**attributes):
    return SimpleNamespace(**attributes)


def _membership_filter(profile_role):
    def filter(**kwargs):
        requested = kwargs.get("company_role__in")
        if requested is None:
            requested = [kwargs.get("company_role")]
        return SimpleNamespace(exists=lambda: profile_role in requested)

    return SimpleNamespace(filter=filter)


class PermissionTests(SimpleTestCase):
    def test_driver_permission_uses_driver_profile_reverse_accessor(self):
        request = _make_request(
            profile=_make_profile(driver_profile=object())
        )
        self.assertTrue(IsDriver().has_permission(request, view=None))
        self.assertEqual(
            DriverProfile._meta.get_field("user").remote_field.related_name,
            "driver_profile",
        )

    def test_driver_permission_denies_without_driver_profile(self):
        request = _make_request(profile=_make_profile())
        self.assertFalse(IsDriver().has_permission(request, view=None))

    def test_customer_permission_uses_customer_profile_reverse_accessor(self):
        request = _make_request(profile=_make_profile(customer_profile=object()))
        self.assertTrue(IsCustomer().has_permission(request, view=None))

    def test_customer_permission_denies_without_customer_profile(self):
        request = _make_request(profile=_make_profile())
        self.assertFalse(IsCustomer().has_permission(request, view=None))

    def test_fleet_manager_allows_owner_and_manager(self):
        for role in ("owner", "manager"):
            request = _make_request(
                profile=_make_profile(company_memberships=_membership_filter(role))
            )
            self.assertTrue(IsFleetManager().has_permission(request, view=None), role)

    def test_fleet_manager_denies_dispatcher_and_staff(self):
        for role in ("dispatcher", "staff"):
            request = _make_request(
                profile=_make_profile(company_memberships=_membership_filter(role))
            )
            self.assertFalse(IsFleetManager().has_permission(request, view=None), role)

    def test_business_user_uses_company_role_field(self):
        request = _make_request(
            profile=_make_profile(
                company_memberships=SimpleNamespace(
                    filter=lambda **kwargs: SimpleNamespace(exists=lambda: kwargs.get("company_role") == "owner")
                )
            )
        )
        self.assertTrue(IsBusinessUser().has_permission(request, view=None))

    def test_admin_uses_company_role_field(self):
        request = _make_request(
            profile=_make_profile(
                company_memberships=SimpleNamespace(
                    filter=lambda **kwargs: SimpleNamespace(exists=lambda: kwargs.get("company_role") == "owner")
                )
            )
        )
        self.assertTrue(IsAdmin().has_permission(request, view=None))

    def test_active_account_requires_active_status(self):
        active_request = _make_request(profile=_make_profile(), account_status="active")
        self.assertTrue(IsActiveAccount().has_permission(active_request, view=None))
        for status in ("pending", "suspended", "closed"):
            request = _make_request(profile=_make_profile(), account_status=status)
            self.assertFalse(IsActiveAccount().has_permission(request, view=None), status)

    def test_supabase_authenticated_requires_profile(self):
        self.assertTrue(
            IsSupabaseAuthenticated().has_permission(
                _make_request(profile=_make_profile()), view=None
            )
        )
        self.assertFalse(
            IsSupabaseAuthenticated().has_permission(_make_request(profile=None), view=None)
        )

    def test_booking_fares_and_currency_are_read_only(self):
        serializer = BookingSerializer()
        self.assertTrue(serializer.fields["estimated_fare"].read_only)
        self.assertTrue(serializer.fields["final_fare"].read_only)
        self.assertTrue(serializer.fields["currency"].read_only)
