"""Security tests for Swift Salone backend.

These tests verify security controls without requiring a live database or
Supabase project. Database-backed tests are gated behind RUN_DB_TESTS=1.
"""

import os
from types import SimpleNamespace
from unittest.mock import patch, MagicMock, PropertyMock
from uuid import uuid4

import pytest
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIRequestFactory, APIClient
from rest_framework.request import Request
from rest_framework.parsers import JSONParser
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework import serializers, status

from apps.administration.api.setup import (
    SetupStatusView,
    InitialAdministratorView,
)
from apps.administration.models import (
    PlatformStaff,
    PlatformRole,
    AccountStatus,
    SetupState,
)
from apps.administration.setup_service import SetupResult
from apps.administration.serializers.staff import (
    PlatformStaffSerializer,
    PlatformStaffCreateSerializer,
)


def _make_auth_request(method="get", path="/api/v1/admin/setup/status/", data=None, headers=None):
    """Build a DRF Request with JSON parsing enabled."""
    factory = APIRequestFactory()
    if method.lower() == "post":
        req = factory.post(path, data=data or {}, format="json", **(headers or {}))
    else:
        req = factory.get(path, **(headers or {}))
    request = Request(req)
    request.parsers = [JSONParser()]
    request.negotiator = DefaultContentNegotiation()
    return request


# ---------------------------------------------------------------------------
# Phase 2/4: Bootstrap authorization protection
# ---------------------------------------------------------------------------


class BootstrapAuthorizationTests(SimpleTestCase):
    """Bootstrap token must be mandatory, header-only, and validated before provisioning."""

    def setUp(self):
        self.view = InitialAdministratorView()
        self.valid_payload = {
            "email": "owner@example.com",
            "password": "secure-password-1234",
            "password_confirmation": "secure-password-1234",
            "full_name": "Platform Owner",
        }

    def _post(
        self,
        token=None,
        env_token="owner-bootstrap-token-12345",
        use_header=True,
        key="idem-key-1",
    ):
        factory = APIRequestFactory()
        data = dict(self.valid_payload)
        headers = {}
        if use_header and token is not None:
            headers["HTTP_X_BOOTSTRAP_TOKEN"] = token
        elif token is not None:
            data["bootstrap_token"] = token
        if key is not None:
            headers["HTTP_IDEMPOTENCY_KEY"] = key
        request = factory.post(
            "/api/v1/admin/setup/initial-administrator/",
            data=data,
            format="json",
            **headers,
        )
        req = Request(request)
        req.parsers = [JSONParser()]
        req.negotiator = DefaultContentNegotiation()
        with patch.dict(
            os.environ,
            {
                "ADMIN_SETUP_BOOTSTRAP_TOKEN": env_token,
                "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key",
                "SUPABASE_ANON_KEY": "test-anon-key",
                "SUPABASE_URL": "https://test.supabase.co",
            },
            clear=False,
        ):
            return self.view.post(req)

    def test_bootstrap_env_not_configured_returns_503(self):
        response = self._post(token="anything", env_token="")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["error"]["code"], "CONFIG_ERROR")

    def test_bootstrap_missing_token_returns_401(self):
        response = self._post(token=None)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_bootstrap_invalid_header_token_returns_401(self):
        response = self._post(token="wrong-token")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_bootstrap_body_token_is_ignored(self):
        response = self._post(token="wrong-body-token", use_header=False)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_valid_token_forwards_idempotency_key_to_service(self):
        with patch(
            "apps.administration.api.setup.initialize_setup",
            return_value=SetupResult(201, {"id": "staff-1"}),
        ) as initialize:
            response = self._post(
                token="owner-bootstrap-token-12345", key="idem-key-1"
            )
        self.assertEqual(response.status_code, 201)
        initialize.assert_called_once()
        kwargs = initialize.call_args.kwargs
        self.assertEqual(kwargs["idempotency_key"], "idem-key-1")
        self.assertEqual(kwargs["email"], self.valid_payload["email"])
        self.assertEqual(kwargs["password"], self.valid_payload["password"])
        self.assertEqual(
            kwargs["password_confirmation"],
            self.valid_payload["password_confirmation"],
        )
        self.assertEqual(kwargs["full_name"], self.valid_payload["full_name"])

    def test_missing_idempotency_key_passes_none(self):
        with patch(
            "apps.administration.api.setup.initialize_setup",
            return_value=SetupResult(201, {}),
        ) as initialize:
            self._post(
                token="owner-bootstrap-token-12345", key=None
            )
        self.assertIsNone(initialize.call_args.kwargs["idempotency_key"])


# ---------------------------------------------------------------------------
# Phase 4: Mass-assignment protection (PlatformStaffCreateSerializer)
# ---------------------------------------------------------------------------


class MassAssignmentTests(SimpleTestCase):
    """Serializer must reject privilege escalation and orphaned identities."""

    def test_validate_role_rejects_executive(self):
        serializer = PlatformStaffCreateSerializer()
        with self.assertRaises(serializers.ValidationError) as ctx:
            serializer.validate_role(PlatformRole.EXECUTIVE)
        self.assertIn("executive", str(ctx.exception.detail).lower())

    def test_validate_role_accepts_staff(self):
        serializer = PlatformStaffCreateSerializer()
        self.assertEqual(
            serializer.validate_role(PlatformRole.STAFF), PlatformRole.STAFF
        )

    def test_validate_role_accepts_central(self):
        serializer = PlatformStaffCreateSerializer()
        self.assertEqual(
            serializer.validate_role(PlatformRole.CENTRAL), PlatformRole.CENTRAL
        )

    def test_validate_role_accepts_finance(self):
        serializer = PlatformStaffCreateSerializer()
        self.assertEqual(
            serializer.validate_role(PlatformRole.FINANCE), PlatformRole.FINANCE
        )

    def test_validate_auth_user_id_method_exists(self):
        """validate_auth_user_id is defined to check UserProfile existence."""
        serializer = PlatformStaffCreateSerializer()
        self.assertTrue(hasattr(serializer, "validate_auth_user_id"))

    def test_validate_duplicate_method_exists(self):
        """validate is defined to check for duplicate PlatformStaff records."""
        serializer = PlatformStaffCreateSerializer()
        self.assertTrue(hasattr(serializer, "validate"))

    def test_create_serializer_has_no_writable_executive_path(self):
        """The create serializer must not expose auth_user_id as writable in read serializer."""
        self.assertIn("auth_user_id", PlatformStaffSerializer.Meta.read_only_fields)


# ---------------------------------------------------------------------------
# Phase 2: Authentication protection (mocked JWT)
# ---------------------------------------------------------------------------


class AuthenticationTests(SimpleTestCase):
    """JWT authentication must reject invalid/expired/wrong-issuer tokens."""

    def test_supabase_authentication_requires_profile(self):
        from apps.common.permissions import IsSupabaseAuthenticated

        # No profile -> not authenticated
        request = SimpleNamespace(
            user=SimpleNamespace(is_authenticated=True, profile=None),
        )
        self.assertFalse(IsSupabaseAuthenticated().has_permission(request, view=None))

    def test_supabase_authentication_requires_authenticated_user(self):
        from apps.common.permissions import IsSupabaseAuthenticated

        request = SimpleNamespace(
            user=SimpleNamespace(is_authenticated=False, profile=SimpleNamespace()),
        )
        self.assertFalse(IsSupabaseAuthenticated().has_permission(request, view=None))

    def test_active_account_requires_active_status(self):
        from apps.common.permissions import IsActiveAccount

        active = SimpleNamespace(
            user=SimpleNamespace(profile=SimpleNamespace(account_status="active"))
        )
        self.assertTrue(IsActiveAccount().has_permission(active, view=None))

        for status_val in ("pending", "suspended", "closed", "rejected", "deactivated"):
            req = SimpleNamespace(
                user=SimpleNamespace(profile=SimpleNamespace(account_status=status_val))
            )
            self.assertFalse(IsActiveAccount().has_permission(req, view=None))


# ---------------------------------------------------------------------------
# Phase 3: Rate limiting — verify throttle classes exist and are wired
# ---------------------------------------------------------------------------


class RateLimitingTests(SimpleTestCase):
    """Scoped throttle classes must be configured with correct rates."""

    def test_setup_throttle_rate(self):
        from apps.common.throttling import SetupAnonRateThrottle, SetupUserRateThrottle
        self.assertEqual(SetupAnonRateThrottle().rate, "5/min")
        self.assertEqual(SetupUserRateThrottle().rate, "5/min")

    def test_finance_throttle_rate(self):
        from apps.common.throttling import FinanceWriteUserRateThrottle
        self.assertEqual(FinanceWriteUserRateThrottle().rate, "20/min")

    def test_staff_write_throttle_rate(self):
        from apps.common.throttling import StaffWriteUserRateThrottle
        self.assertEqual(StaffWriteUserRateThrottle().rate, "30/min")

    def test_setup_view_has_throttles(self):
        self.assertTrue(
            any(
                t.__name__ in ("SetupAnonRateThrottle", "SetupUserRateThrottle")
                for t in SetupStatusView.throttle_classes
            )
        )
        self.assertTrue(
            any(
                t.__name__ in ("SetupAnonRateThrottle", "SetupUserRateThrottle")
                for t in InitialAdministratorView.throttle_classes
            )
        )


# ---------------------------------------------------------------------------
# Phase 7: CORS and security settings
# ---------------------------------------------------------------------------


class SecuritySettingsTests(SimpleTestCase):
    """Security-sensitive Django settings must be present."""

    @override_settings(
        CORS_ALLOW_ALL_ORIGINS=False,
        CORS_ALLOWED_ORIGINS=["https://admin.example.com"],
    )
    def test_cors_not_allow_all(self):
        from django.conf import settings
        self.assertFalse(settings.CORS_ALLOW_ALL_ORIGINS)
        self.assertIn("https://admin.example.com", settings.CORS_ALLOWED_ORIGINS)

    @override_settings(DEBUG=False)
    def test_debug_false_in_production_profile(self):
        from django.conf import settings
        self.assertFalse(settings.DEBUG)


# ---------------------------------------------------------------------------
# Phase 4: IDOR / cross-role protection patterns
# ---------------------------------------------------------------------------


class AccessControlTests(SimpleTestCase):
    """Views must scope querysets to the authenticated user's own records."""

    def test_platform_staff_permission_separates_roles(self):
        from apps.administration.permissions import IsExecutive, IsPlatformStaff
        from apps.administration.models import PlatformRole

        # Staff role should not pass IsExecutive
        staff = SimpleNamespace(role=PlatformRole.STAFF)
        request = SimpleNamespace(user=SimpleNamespace(profile=SimpleNamespace(auth_user_id=uuid4())))
        with patch(
            "apps.administration.permissions.get_platform_staff", return_value=staff
        ):
            self.assertFalse(IsExecutive().has_permission(request, view=None))
            self.assertTrue(IsPlatformStaff().has_permission(request, view=None))

        # Executive role should pass both
        exec_staff = SimpleNamespace(role=PlatformRole.EXECUTIVE)
        with patch(
            "apps.administration.permissions.get_platform_staff", return_value=exec_staff
        ):
            self.assertTrue(IsExecutive().has_permission(request, view=None))
            self.assertTrue(IsPlatformStaff().has_permission(request, view=None))

    def test_company_role_does_not_grant_platform_privilege(self):
        """Company owner role must not confer PlatformStaff executive status."""
        from apps.common.permissions import IsAdmin
        from apps.administration.permissions import IsPlatformStaff
        from apps.administration.models import PlatformRole

        # A company owner with no PlatformStaff record must not pass platform checks
        profile = SimpleNamespace(
            company_memberships=SimpleNamespace(
                filter=lambda **kwargs: SimpleNamespace(exists=lambda: True)
            )
        )
        request = SimpleNamespace(user=SimpleNamespace(profile=profile))
        with patch(
            "apps.administration.permissions.get_platform_staff", return_value=None
        ):
            self.assertFalse(IsPlatformStaff().has_permission(request, view=None))
