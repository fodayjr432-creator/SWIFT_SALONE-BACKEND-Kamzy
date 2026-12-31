"""Tests for one-time Super Administrator provisioning.

Tests that require the database are gated behind ``RUN_DB_TESTS=1`` and target
a disposable test schema only — never production.
"""

import os
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from uuid import uuid4

import pytest
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.parsers import JSONParser
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.request import Request
from rest_framework import status

from apps.administration.api.setup import (
    SetupStatusView,
    InitialAdministratorView,
    IdentityMeView,
)
from apps.administration.models import (
    PlatformStaff,
    PlatformRole,
    AccountStatus,
    SetupState,
    AdminAuditLog,
)


# ---------------------------------------------------------------------------
# Unit tests (no database required)
# ---------------------------------------------------------------------------


class SupabaseProvisioningHelperTests(SimpleTestCase):
    """Unit tests for Supabase provisioning helper methods (no DB)."""

    def setUp(self):
        self.view = InitialAdministratorView()
        self.service_key = "test-service-role-key"
        self.supabase_url = "https://test.supabase.co"

    @patch("apps.administration.api.setup.requests.post")
    def test_provision_supabase_user_returns_id_on_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.ok = True
        mock_resp.json.return_value = {"id": str(uuid4())}
        mock_post.return_value = mock_resp

        result = self.view._provision_supabase_user(
            self.service_key, self.supabase_url, "a@b.com", "password123", "Name"
        )
        self.assertIsNotNone(result)
        mock_post.assert_called_once()

    @patch("apps.administration.api.setup.requests.post")
    def test_provision_supabase_user_handles_network_error(self, mock_post):
        import requests
        mock_post.side_effect = requests.RequestException("network down")

        result = self.view._provision_supabase_user(
            self.service_key, self.supabase_url, "a@b.com", "password123", "Name"
        )
        self.assertIsNone(result)

    @patch("apps.administration.api.setup.requests.post")
    def test_provision_supabase_user_handles_existing_account(
        self, mock_post
    ):
        mock_create_resp = MagicMock()
        mock_create_resp.status_code = 400
        mock_create_resp.ok = False
        mock_create_resp.json.return_value = {
            "error": {"msg": "User already registered"}
        }
        mock_post.return_value = mock_create_resp

        with patch.object(
            self.view, "_lookup_supabase_user_by_email", return_value=str(uuid4())
        ) as mock_lookup:
            result = self.view._provision_supabase_user(
                self.service_key, self.supabase_url, "a@b.com", "password123", "Name"
            )
            self.assertIsNotNone(result)
            mock_lookup.assert_called_once_with(
                self.service_key, self.supabase_url, "a@b.com"
            )

    @patch("apps.administration.api.setup.requests.get")
    def test_lookup_supabase_user_by_email_returns_id(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.ok = True
        mock_resp.json.return_value = {"users": [{"id": str(uuid4())}]}
        mock_get.return_value = mock_resp

        result = self.view._lookup_supabase_user_by_email(
            self.service_key, self.supabase_url, "a@b.com"
        )
        self.assertIsNotNone(result)

    @patch("apps.administration.api.setup.requests.get")
    def test_lookup_supabase_user_by_email_returns_none_when_empty(
        self, mock_get
    ):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.ok = True
        mock_resp.json.return_value = {"users": []}
        mock_get.return_value = mock_resp

        result = self.view._lookup_supabase_user_by_email(
            self.service_key, self.supabase_url, "a@b.com"
        )
        self.assertIsNone(result)


class SetupStatusViewUnitTests(SimpleTestCase):
    """Unit tests for SetupStatusView (mocked models, no DB)."""

    def test_setup_required_when_no_executive(self):
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = False
            view = SetupStatusView()
            factory = APIRequestFactory()
            request = Request(factory.get("/api/v1/admin/setup/status/"))
            response = view.get(request)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.data["setup_required"])

    def test_setup_not_required_when_executive_exists(self):
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = True
            view = SetupStatusView()
            factory = APIRequestFactory()
            request = Request(factory.get("/api/v1/admin/setup/status/"))
            response = view.get(request)
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.data["setup_required"])


class _NoOpAtomic:
    """No-op stand-in for ``django.db.transaction.atomic`` in unit tests.

    All model interactions in the provisioning path are mocked, so no real
    database connection is needed and none is made.
    """

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class InitialAdministratorViewBootstrapTests(SimpleTestCase):
    """Bootstrap authorization for InitialAdministratorView (no DB).

    Verifies the owner-only bootstrap credential is enforced before any
    provisioning occurs. These tests intentionally do not touch the database.
    """

    def setUp(self):
        self.view = InitialAdministratorView()
        self.path = "/api/v1/admin/setup/initial-administrator/"
        self.valid_payload = {
            "email": "owner@example.com",
            "password": "secure-password-1234",
            "full_name": "Platform Owner",
        }

    def _post(self, token=None, env_token="owner-bootstrap-token-12345", use_header=True):
        factory = APIRequestFactory()
        data = dict(self.valid_payload)
        headers = {}
        if use_header and token is not None:
            headers["HTTP_X_BOOTSTRAP_TOKEN"] = token
        elif token is not None:
            data["bootstrap_token"] = token
        request = factory.post(self.path, data=data, format="json", **headers)
        req = Request(request)
        req.parsers = [JSONParser()]
        req.negotiator = DefaultContentNegotiation()
        with patch.dict(
            os.environ,
            {
                "ADMIN_SETUP_BOOTSTRAP_TOKEN": env_token,
                "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key",
                "SUPABASE_URL": "https://test.supabase.co",
            },
            clear=False,
        ):
            return self.view.post(req)

    def test_bootstrap_env_not_configured_returns_503(self):
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = False
            response = self._post(token="anything", env_token="")
        self.assertEqual(response.status_code, 503)
        self.assertIn("configured", response.data["detail"])

    def test_bootstrap_missing_token_returns_401(self):
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = False
            response = self._post(token=None)
        self.assertEqual(response.status_code, 401)
        self.assertIn("Bootstrap authorization", response.data["detail"])

    def test_bootstrap_invalid_header_token_returns_401(self):
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = False
            response = self._post(token="wrong-token")
        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid bootstrap", response.data["detail"])

    def test_bootstrap_body_field_is_read(self):
        # A wrong token supplied via the body field must be rejected as invalid
        # (not "missing"), proving the body field is read.
        with patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_objects:
            mock_objects.filter.return_value.exists.return_value = False
            response = self._post(
                token="wrong-body-token", use_header=False
            )
        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid bootstrap", response.data["detail"])

    @patch("apps.administration.api.setup.AdminAuditLog.objects")
    def test_valid_bootstrap_proceeds_to_provisioning(self, mock_audit_objects):
        supabase_uid = uuid4()
        staff_id = uuid4()
        mock_audit_objects.create.return_value = MagicMock()

        with patch(
            "django.db.transaction.atomic", return_value=_NoOpAtomic()
        ), patch(
            "apps.administration.api.setup.PlatformStaff.objects"
        ) as mock_staff_objects, patch(
            "apps.administration.api.setup.SetupState.objects"
        ) as mock_state_objects:
            mock_staff_objects.filter.return_value.exists.return_value = False
            mock_staff_objects.filter.return_value.first.return_value = None
            mock_staff = MagicMock()
            mock_staff.id = staff_id
            mock_staff.role = PlatformRole.EXECUTIVE
            mock_staff_objects.create.return_value = mock_staff

            mock_state = MagicMock()
            mock_state.is_setup_required = True
            mock_state_objects.select_for_update.return_value.get_or_create.return_value = (
                mock_state,
                True,
            )
            mock_state_objects.select_for_update.return_value.get.return_value = mock_state

            with patch.object(
                self.view,
                "_provision_supabase_user",
                return_value=str(supabase_uid),
            ):
                response = self._post(token="owner-bootstrap-token-12345")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["id"], staff_id)
        self.assertEqual(response.data["role"], PlatformRole.EXECUTIVE)