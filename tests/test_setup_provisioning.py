"""Tests for one-time Super Administrator provisioning.

Mocked unit tests run without a database. Database-backed tests require
``RUN_DB_TESTS=1`` and target the isolated PostgreSQL test schema only — never
production. The setup flow is exercised against a fake Supabase Admin API so
no live Supabase project is required.
"""

import os
import threading
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from django.core.cache import cache
from django.db import connection, connections
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.test import APIClient, APIRequestFactory

from apps.accounts.models import UserProfile
from apps.administration.api.setup import (
    InitialAdministratorView,
    SetupStatusView,
)
from apps.administration.models import (
    AccountStatus,
    AdminAuditLog,
    PlatformRole,
    PlatformStaff,
    SetupAttempt,
    SetupAttemptStatus,
    SetupState,
)
from apps.administration.setup_service import (
    SetupResult,
    _hash_request,
    get_status_data,
    initialize_setup,
)
from apps.common.authentication import SupabaseUser

BOOTSTRAP_TOKEN = "bootstrap-token-for-tests-0123456789"
SERVICE_KEY = "test-service-role-key"
ANON_KEY = "test-anon-key"
SUPABASE_URL = "https://test.supabase.co"
VALID_EMAIL = "owner@example.com"
VALID_PASSWORD = "Correct-Horse-9Battery"
VALID_FULL_NAME = "Platform Owner"
VALID_PASSWORD_2 = "Another-Strong-2468"


def _payload(**overrides):
    data = {
        "email": VALID_EMAIL,
        "password": VALID_PASSWORD,
        "password_confirmation": VALID_PASSWORD,
        "full_name": VALID_FULL_NAME,
    }
    data.update(overrides)
    return data


def _make_request(payload, key=None, token=BOOTSTRAP_TOKEN):
    factory = APIRequestFactory()
    headers = {}
    if token is not None:
        headers["HTTP_X_BOOTSTRAP_TOKEN"] = token
    if key is not None:
        headers["HTTP_IDEMPOTENCY_KEY"] = key
    request = factory.post(
        "/api/v1/admin/setup/initial-administrator/",
        data=payload,
        format="json",
        **headers,
    )
    req = Request(request)
    req.parsers = [JSONParser()]
    req.negotiator = DefaultContentNegotiation()
    return req


def _call_setup(payload, key=None, token=BOOTSTRAP_TOKEN):
    return InitialAdministratorView().post(_make_request(payload, key=key, token=token))


def _make_get(path="/api/v1/admin/setup/status/"):
    request = APIRequestFactory().get(path)
    req = Request(request)
    req.parsers = [JSONParser()]
    req.negotiator = DefaultContentNegotiation()
    return req


def _create_attempt(
    *,
    idempotency_key,
    request_hash,
    status=SetupAttemptStatus.IN_PROGRESS,
    lease_seconds=None,
    retryable=False,
    failure_code="",
    failure_reason="",
    email=VALID_EMAIL,
    full_name=VALID_FULL_NAME,
):
    return SetupAttempt.objects.create(
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        status=status,
        email=email.lower(),
        full_name=full_name,
        retryable=retryable,
        failure_code=failure_code,
        failure_reason=failure_reason,
        lease_expires_at=(
            timezone.now() + timedelta(seconds=lease_seconds)
            if lease_seconds is not None
            else None
        ),
    )


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = {} if payload is None else payload
        self.ok = 200 <= status_code < 300
        self.text = str(self._payload)

    def json(self):
        return self._payload


class FakeSupabase:
    """In-memory stand-in for the Supabase Admin Auth REST API."""

    def __init__(self):
        self._users = {}
        self._by_email = {}
        self._lock = threading.Lock()
        self.create_calls = 0
        self.sign_in_calls = 0
        self.create_status_override = None
        self.sign_in_status_override = None

    def add_user(self, email, password, metadata=None, confirmed=True, user_id=None):
        user_id = str(user_id or uuid4())
        user = {
            "id": user_id,
            "email": email,
            "email_confirmed_at": "2027-01-01T00:00:00Z" if confirmed else None,
            "user_metadata": dict(metadata or {}),
            "raw_user_meta_data": dict(metadata or {}),
            "_password": password,
        }
        with self._lock:
            self._users[user_id] = user
            self._by_email[email.lower()] = user
        self._insert_auth_user(user_id)
        return user

    def _insert_auth_user(self, user_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO auth.users (id) VALUES (%s) ON CONFLICT (id) DO NOTHING",
                [user_id],
            )

    @staticmethod
    def _public_user(user):
        return {key: value for key, value in user.items() if not key.startswith("_")}

    def get(self, url, headers=None, params=None, timeout=None):
        from urllib.parse import urlsplit

        path = urlsplit(url).path
        with self._lock:
            if path == "/auth/v1/admin/users" and params and "email" in params:
                wanted = str(params["email"]).lower()
                matches = [
                    user
                    for user in self._users.values()
                    if str(user.get("email") or "").lower() == wanted
                ]
                return FakeResponse(200, {"users": [self._public_user(user) for user in matches]})
            if path.startswith("/auth/v1/admin/users/"):
                user_id = path.rsplit("/", 1)[-1]
                user = self._users.get(user_id)
                if user is None:
                    return FakeResponse(404, {"error": "User not found"})
                return FakeResponse(200, self._public_user(user))
        return FakeResponse(404, {"error": "Not found"})

    def post(self, url, headers=None, json=None, timeout=None):
        from urllib.parse import urlsplit

        path = urlsplit(url).path
        body = json or {}
        if path == "/auth/v1/admin/users":
            self.create_calls += 1
            if self.create_status_override is not None:
                return FakeResponse(
                    self.create_status_override,
                    {"error": {"msg": "Supabase temporarily unavailable"}},
                )
            email = str(body.get("email") or "").lower()
            with self._lock:
                existing = self._by_email.get(email)
                if existing is not None:
                    return FakeResponse(
                        400, {"error": {"msg": "User already registered"}}
                    )
                user_id = str(uuid4())
                user = {
                    "id": user_id,
                    "email": email,
                    "email_confirmed_at": "2027-01-01T00:00:00Z",
                    "user_metadata": dict(body.get("user_metadata") or {}),
                    "raw_user_meta_data": dict(body.get("user_metadata") or {}),
                    "_password": body.get("password"),
                }
                self._users[user_id] = user
                self._by_email[email] = user
            self._insert_auth_user(user_id)
            return FakeResponse(200, self._public_user(user))
        if path == "/auth/v1/token":
            self.sign_in_calls += 1
            if self.sign_in_status_override is not None:
                return FakeResponse(
                    self.sign_in_status_override,
                    {"error": "invalid login credentials"},
                )
            email = str(body.get("email") or "").lower()
            password = body.get("password")
            with self._lock:
                user = self._by_email.get(email)
                if user is None or user.get("_password") != password:
                    return FakeResponse(401, {"error": "invalid login credentials"})
                return FakeResponse(200, {"user": self._public_user(user)})
        return FakeResponse(404, {"error": "Not found"})


@pytest.fixture
def setup_env(monkeypatch):
    monkeypatch.setenv("ADMIN_SETUP_BOOTSTRAP_TOKEN", BOOTSTRAP_TOKEN)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", SERVICE_KEY)
    monkeypatch.setenv("SUPABASE_ANON_KEY", ANON_KEY)
    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)


@pytest.fixture
def fake_supabase(monkeypatch):
    fake = FakeSupabase()
    mocked_requests = MagicMock()
    mocked_requests.get.side_effect = fake.get
    mocked_requests.post.side_effect = fake.post
    monkeypatch.setattr(
        "apps.administration.setup_service.requests", mocked_requests
    )
    return fake


@pytest.fixture
def setup_context(setup_env, fake_supabase):
    SetupState.objects.get_or_create(pk=1)
    return SimpleNamespace(fake=fake_supabase)


# ---------------------------------------------------------------------------
# Validation and configuration (no database)
# ---------------------------------------------------------------------------


class TestSetupValidation:
    def call(self, **overrides):
        kwargs = dict(
            email=VALID_EMAIL,
            password=VALID_PASSWORD,
            password_confirmation=VALID_PASSWORD,
            full_name=VALID_FULL_NAME,
            idempotency_key=None,
            service_key=SERVICE_KEY,
            anon_key=ANON_KEY,
            supabase_url=SUPABASE_URL,
        )
        kwargs.update(overrides)
        return initialize_setup(**kwargs)

    def assert_validation(self, result):
        assert result.status_code == 400
        assert result.data["error"]["code"] == "VALIDATION_ERROR"
        assert "detail" in result.data

    def test_missing_password_confirmation_is_rejected(self):
        self.assert_validation(self.call(password_confirmation=None))

    def test_password_confirmation_mismatch_is_rejected(self):
        self.assert_validation(
            self.call(password_confirmation="Mismatch-1234567890")
        )

    @pytest.mark.parametrize("password", ["short1234", "alllettersonly", "123456789012"])
    def test_weak_passwords_are_rejected(self, password):
        self.assert_validation(
            self.call(password=password, password_confirmation=password)
        )

    def test_password_equal_to_email_local_part_is_rejected(self):
        email = "verylonglocalname123@example.com"
        password = "verylonglocalname123"
        self.assert_validation(
            self.call(email=email, password=password, password_confirmation=password)
        )

    def test_invalid_email_is_rejected(self):
        self.assert_validation(
            self.call(email="not-an-email", password_confirmation=VALID_PASSWORD)
        )

    def test_missing_required_fields_are_rejected(self):
        self.assert_validation(self.call(email="", full_name=""))
        self.assert_validation(self.call(full_name=""))
        self.assert_validation(self.call(email="   "))

    def test_overlong_email_is_rejected(self):
        self.assert_validation(self.call(email="a" * 250 + "@example.com"))

    def test_overlong_full_name_is_rejected(self):
        self.assert_validation(self.call(full_name="a" * 161))

    @pytest.mark.parametrize(
        "overrides",
        [
            {"email": 123},
            {"password": None},
            {"full_name": 123},
            {"password_confirmation": {}},
            {"idempotency_key": 123},
        ],
    )
    def test_non_string_fields_are_rejected(self, overrides):
        self.assert_validation(self.call(**overrides))

    def test_invalid_idempotency_key_is_rejected(self):
        self.assert_validation(self.call(idempotency_key=""))
        self.assert_validation(self.call(idempotency_key="x" * 161))
        self.assert_validation(self.call(idempotency_key="bad\nkey"))

    def test_missing_service_key_returns_config_error(self):
        result = self.call(service_key="   ")
        assert result.status_code == 503
        assert result.data["error"]["code"] == "CONFIG_ERROR"

    def test_missing_anon_key_returns_config_error(self):
        result = self.call(anon_key="")
        assert result.status_code == 503
        assert result.data["error"]["code"] == "CONFIG_ERROR"

    def test_missing_supabase_url_returns_config_error(self):
        result = self.call(supabase_url="   ")
        assert result.status_code == 503
        assert result.data["error"]["code"] == "CONFIG_ERROR"


# ---------------------------------------------------------------------------
# Bootstrap authorization (no database)
# ---------------------------------------------------------------------------


class TestBootstrapApi(SimpleTestCase):
    def setUp(self):
        self.view = InitialAdministratorView()
        self.payload = _payload()

    def _post(
        self,
        token=BOOTSTRAP_TOKEN,
        key="idem-key-1",
        payload=None,
        env_token=BOOTSTRAP_TOKEN,
    ):
        data = dict(self.payload if payload is None else payload)
        headers = {}
        if token is not None:
            headers["HTTP_X_BOOTSTRAP_TOKEN"] = token
        if key is not None:
            headers["HTTP_IDEMPOTENCY_KEY"] = key
        request = APIRequestFactory().post(
            "/api/v1/admin/setup/initial-administrator/",
            data=data,
            format="json",
            **headers,
        )
        req = Request(request)
        req.parsers = [JSONParser()]
        req.negotiator = DefaultContentNegotiation()
        env = {
            "ADMIN_SETUP_BOOTSTRAP_TOKEN": env_token,
            "SUPABASE_SERVICE_ROLE_KEY": SERVICE_KEY,
            "SUPABASE_ANON_KEY": ANON_KEY,
            "SUPABASE_URL": SUPABASE_URL,
        }
        with patch.dict(os.environ, env, clear=False):
            return self.view.post(req)

    def test_missing_header_returns_401(self):
        response = self._post(token=None)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_invalid_header_returns_401(self):
        response = self._post(token="wrong-token")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_body_token_is_not_accepted(self):
        payload = dict(self.payload, bootstrap_token=BOOTSTRAP_TOKEN)
        response = self._post(token=None, payload=payload)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "UNAUTHORIZED")

    def test_missing_env_returns_503(self):
        response = self._post(env_token="")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["error"]["code"], "CONFIG_ERROR")

    def test_valid_request_forwards_header_key_and_credentials(self):
        with patch(
            "apps.administration.api.setup.initialize_setup",
            return_value=SetupResult(201, {"id": "staff-1"}),
        ) as initialize:
            response = self._post(key="idem-key-1")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data, {"id": "staff-1"})
        initialize.assert_called_once()
        kwargs = initialize.call_args.kwargs
        self.assertEqual(kwargs["email"], VALID_EMAIL)
        self.assertEqual(kwargs["password"], VALID_PASSWORD)
        self.assertEqual(kwargs["password_confirmation"], VALID_PASSWORD)
        self.assertEqual(kwargs["full_name"], VALID_FULL_NAME)
        self.assertEqual(kwargs["idempotency_key"], "idem-key-1")
        self.assertEqual(kwargs["service_key"], SERVICE_KEY)
        self.assertEqual(kwargs["anon_key"], ANON_KEY)
        self.assertEqual(kwargs["supabase_url"], SUPABASE_URL)

    def test_missing_idempotency_header_passes_none(self):
        with patch(
            "apps.administration.api.setup.initialize_setup",
            return_value=SetupResult(201, {}),
        ) as initialize:
            self._post(key=None)
        self.assertIsNone(initialize.call_args.kwargs["idempotency_key"])


class TestSetupStatusApi(SimpleTestCase):
    def test_status_returns_service_payload(self):
        payload = {
            "setup_required": True,
            "setup_completed": False,
            "consistent": True,
            "setup_state_available": True,
            "setup_in_progress": False,
            "attempt_id": None,
            "attempt_status": None,
            "attempt_stale": False,
            "manual_review_required": False,
        }
        with patch(
            "apps.administration.api.setup.get_status_data", return_value=payload
        ):
            response = SetupStatusView().get(_make_get())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, payload)

    def test_status_view_is_public_and_throttled(self):
        self.assertEqual(SetupStatusView.permission_classes, [])
        names = {cls.__name__ for cls in SetupStatusView.throttle_classes}
        self.assertIn("SetupAnonRateThrottle", names)
        self.assertIn("SetupUserRateThrottle", names)


# ---------------------------------------------------------------------------
# Database-backed provisioning flows
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestSetupDatabase:
    def test_successful_setup_creates_profile_staff_audit_and_completes_state(
        self, setup_context
    ):
        response = _call_setup(_payload(), key="idem-success")

        assert response.status_code == 201
        data = response.data
        assert data["role"] == PlatformRole.EXECUTIVE
        assert data["idempotent_replay"] is False
        auth_user_id = UUID(data["auth_user_id"])

        profile = UserProfile.objects.get(auth_user_id=auth_user_id)
        assert profile.public_id is not None
        assert profile.email == VALID_EMAIL
        assert profile.full_name == VALID_FULL_NAME
        assert profile.account_status == AccountStatus.ACTIVE

        staff = PlatformStaff.objects.get(auth_user_id=auth_user_id)
        assert staff.role == PlatformRole.EXECUTIVE
        assert staff.is_active is True
        assert staff.account_status == AccountStatus.ACTIVE

        assert AdminAuditLog.objects.count() == 2
        attempt = SetupAttempt.objects.get(pk=data["setup_attempt_id"])
        assert attempt.status == SetupAttemptStatus.COMPLETED
        assert attempt.profile_id == profile.id
        assert attempt.staff_id == staff.id
        assert attempt.auth_user_id == auth_user_id
        assert attempt.retryable is False

        state = SetupState.objects.get(pk=1)
        assert state.is_setup_required is False
        assert state.setup_in_progress is False
        assert state.setup_completed_at is not None
        assert state.setup_completed_by == auth_user_id

        supabase_user = setup_context.fake._users[str(auth_user_id)]
        assert (
            supabase_user["user_metadata"]["setup_attempt_id"]
            == str(attempt.id)
        )

    def test_idempotent_replay_returns_200_and_does_not_duplicate(self, setup_context):
        first = _call_setup(_payload(), key="idem-replay")
        assert first.status_code == 201

        second = _call_setup(_payload(), key="idem-replay")
        assert second.status_code == 200
        assert second.data["idempotent_replay"] is True
        assert second.data["id"] == first.data["id"]
        assert second.data["profile_id"] == first.data["profile_id"]

        assert UserProfile.objects.count() == 1
        assert PlatformStaff.objects.count() == 1
        assert AdminAuditLog.objects.count() == 2
        assert SetupAttempt.objects.count() == 1

    def test_idempotency_key_reused_with_different_payload_returns_409(
        self, setup_context
    ):
        first = _call_setup(_payload(), key="idem-reuse")
        assert first.status_code == 201

        response = _call_setup(
            _payload(password=VALID_PASSWORD_2, password_confirmation=VALID_PASSWORD_2),
            key="idem-reuse",
        )
        assert response.status_code == 409
        assert response.data["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
        assert UserProfile.objects.count() == 1
        assert AdminAuditLog.objects.count() == 2

    def test_same_request_without_idempotency_key_is_deduplicated(self, setup_context):
        first = _call_setup(_payload(), key=None)
        assert first.status_code == 201

        second = _call_setup(_payload(), key=None)
        assert second.status_code == 200
        assert second.data["idempotent_replay"] is True
        assert SetupAttempt.objects.count() == 1

    @pytest.mark.parametrize("missing", ["service_key", "anon_key", "url"])
    def test_missing_supabase_credentials_returns_503_without_attempt(
        self, setup_context, monkeypatch, missing
    ):
        if missing == "service_key":
            monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "")
        elif missing == "anon_key":
            monkeypatch.setenv("SUPABASE_ANON_KEY", "")
        else:
            monkeypatch.setenv("SUPABASE_URL", "   ")

        response = _call_setup(_payload(), key="idem-config")

        assert response.status_code == 503
        assert response.data["error"]["code"] == "CONFIG_ERROR"
        assert SetupAttempt.objects.count() == 0
        assert UserProfile.objects.count() == 0
        assert PlatformStaff.objects.count() == 0

    @pytest.mark.parametrize(
        "payload",
        [
            _payload(password_confirmation=None),
            _payload(password_confirmation="Mismatch-1234567890"),
            _payload(password="short1234", password_confirmation="short1234"),
            _payload(email="not-an-email"),
            _payload(full_name=""),
        ],
    )
    def test_invalid_payload_returns_400_without_supabase_calls(
        self, setup_context, payload
    ):
        response = _call_setup(payload, key="idem-validation")

        assert response.status_code == 400
        assert response.data["error"]["code"] == "VALIDATION_ERROR"
        assert setup_context.fake.create_calls == 0
        assert setup_context.fake.sign_in_calls == 0
        assert SetupAttempt.objects.count() == 0

    @pytest.mark.parametrize(
        "overrides",
        [
            {"email": 123},
            {"password": None},
            {"full_name": 123},
            {"password_confirmation": {}},
        ],
    )
    def test_non_string_api_payloads_return_400(self, setup_context, overrides):
        response = _call_setup(_payload(**overrides), key="idem-types")

        assert response.status_code == 400
        assert response.data["error"]["code"] == "VALIDATION_ERROR"
        assert SetupAttempt.objects.count() == 0

    def test_overlong_idempotency_key_returns_400(self, setup_context):
        response = _call_setup(_payload(), key="k" * 161)

        assert response.status_code == 400
        assert response.data["error"]["code"] == "VALIDATION_ERROR"
        assert SetupAttempt.objects.count() == 0

    def test_missing_setup_state_returns_503(self, setup_context):
        SetupState.objects.filter(pk=1).delete()

        response = _call_setup(_payload(), key="idem-state")

        assert response.status_code == 503
        assert response.data["error"]["code"] == "SETUP_STATE_UNAVAILABLE"
        assert SetupAttempt.objects.count() == 0

    def test_existing_identity_with_matching_metadata_is_linked(self, setup_context):
        key = "idem-existing"
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        attempt = _create_attempt(
            idempotency_key=key,
            request_hash=request_hash,
            lease_seconds=-60,
        )
        setup_context.fake.add_user(
            VALID_EMAIL,
            VALID_PASSWORD,
            metadata={
                "setup_attempt_id": str(attempt.id),
                "full_name": VALID_FULL_NAME,
            },
        )

        response = _call_setup(_payload(), key=key)

        assert response.status_code == 201
        assert setup_context.fake.create_calls == 1
        assert setup_context.fake.sign_in_calls == 1

        profile = UserProfile.objects.get(email=VALID_EMAIL)
        assert profile.auth_user_id == UUID(response.data["auth_user_id"])
        attempt.refresh_from_db()
        assert attempt.status == SetupAttemptStatus.COMPLETED
        assert attempt.recovery_count == 1

    def test_partial_profile_recovery_creates_missing_staff(self, setup_context):
        key = "idem-partial-profile"
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        attempt = _create_attempt(
            idempotency_key=key,
            request_hash=request_hash,
            lease_seconds=-60,
        )
        user = setup_context.fake.add_user(
            VALID_EMAIL,
            VALID_PASSWORD,
            metadata={
                "setup_attempt_id": str(attempt.id),
                "full_name": VALID_FULL_NAME,
            },
        )
        auth_user_id = UUID(user["id"])
        UserProfile.objects.create(
            auth_user_id=auth_user_id,
            public_id=uuid4(),
            email=VALID_EMAIL,
            full_name=VALID_FULL_NAME,
            account_status=AccountStatus.ACTIVE,
            email_verified_at=timezone.now(),
        )

        response = _call_setup(_payload(), key=key)

        assert response.status_code == 201
        assert UserProfile.objects.filter(auth_user_id=auth_user_id).count() == 1
        staff = PlatformStaff.objects.get(auth_user_id=auth_user_id)
        assert staff.role == PlatformRole.EXECUTIVE
        assert staff.account_status == AccountStatus.ACTIVE
        assert staff.is_active is True

    def test_repeated_stale_attempt_is_manual_review(self, setup_context):
        key = "idem-stale-limit"
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        attempt = _create_attempt(
            idempotency_key=key,
            request_hash=request_hash,
            lease_seconds=-60,
        )
        attempt.recovery_count = 3
        attempt.save(update_fields=["recovery_count"])

        response = _call_setup(_payload(), key=key)

        assert response.status_code == 409
        assert response.data["error"]["code"] == "MANUAL_REVIEW_REQUIRED"
        assert response.data["error"]["failure_code"] == "STALE_ATTEMPT_EXPIRED"
        attempt.refresh_from_db()
        assert attempt.status == SetupAttemptStatus.FAILED
        assert attempt.retryable is False
        assert attempt.locked_by == ""

    def test_metadata_mismatch_requires_manual_review(self, setup_context):
        key = "idem-mismatch"
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        attempt = _create_attempt(
            idempotency_key=key,
            request_hash=request_hash,
            lease_seconds=-60,
        )
        setup_context.fake.add_user(
            VALID_EMAIL,
            VALID_PASSWORD,
            metadata={"full_name": VALID_FULL_NAME},
        )

        response = _call_setup(_payload(), key=key)

        assert response.status_code == 409
        assert response.data["error"]["code"] == "MANUAL_REVIEW_REQUIRED"
        assert (
            response.data["error"]["failure_code"]
            == "ATTEMPT_METADATA_MISMATCH"
        )
        assert UserProfile.objects.count() == 0
        assert PlatformStaff.objects.count() == 0

        attempt.refresh_from_db()
        assert attempt.status == SetupAttemptStatus.FAILED
        assert attempt.retryable is False
        assert attempt.failure_code == "ATTEMPT_METADATA_MISMATCH"

    def test_active_lease_blocks_new_attempt(self, setup_context):
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        _create_attempt(
            idempotency_key="other-key",
            request_hash=request_hash,
            lease_seconds=60,
        )

        response = _call_setup(_payload(), key="idem-active")

        assert response.status_code == 409
        assert response.data["error"]["code"] == "SETUP_IN_PROGRESS"
        assert setup_context.fake.create_calls == 0
        assert UserProfile.objects.count() == 0

    def test_non_retryable_failure_requires_manual_review(self, setup_context):
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        _create_attempt(
            idempotency_key="old-key",
            request_hash=request_hash,
            status=SetupAttemptStatus.FAILED,
            retryable=False,
            failure_code="PROFILE_EMAIL_CONFLICT",
            failure_reason="prior conflict",
        )

        response = _call_setup(_payload(), key="new-key")

        assert response.status_code == 409
        assert response.data["error"]["code"] == "MANUAL_REVIEW_REQUIRED"
        assert (
            response.data["error"]["failure_code"] == "PROFILE_EMAIL_CONFLICT"
        )
        assert setup_context.fake.create_calls == 0
        assert UserProfile.objects.count() == 0

    def test_retryable_failure_can_be_retried(self, setup_context):
        key = "idem-retry"
        request_hash = _hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME)
        attempt = _create_attempt(
            idempotency_key=key,
            request_hash=request_hash,
            status=SetupAttemptStatus.FAILED,
            retryable=True,
            failure_code="SETUP_COMMIT_FAILED",
            failure_reason="transient",
        )

        response = _call_setup(_payload(), key=key)

        assert response.status_code == 201
        attempt.refresh_from_db()
        assert attempt.status == SetupAttemptStatus.COMPLETED
        assert attempt.recovery_count == 1
        assert UserProfile.objects.count() == 1

    def test_commit_failure_is_retryable_and_recovers(self, setup_context):
        key = "idem-commit"
        original_create = UserProfile.objects.create
        calls = {"count": 0}

        def flaky_create(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("simulated commit failure")
            return original_create(*args, **kwargs)

        with patch.object(UserProfile.objects, "create", side_effect=flaky_create):
            first = _call_setup(_payload(), key=key)

        assert first.status_code == 500
        assert first.data["error"]["code"] == "COMMIT_FAILED"
        assert first.data["error"]["retryable"] is True
        assert (
            SetupAttempt.objects.get(pk=first.data["attempt_id"]).retryable
            is True
        )

        second = _call_setup(_payload(), key=key)
        assert second.status_code == 201
        assert UserProfile.objects.count() == 1
        attempt = SetupAttempt.objects.get(pk=second.data["setup_attempt_id"])
        assert attempt.status == SetupAttemptStatus.COMPLETED


@pytest.mark.django_db(transaction=True)
@pytest.mark.django_db
class TestSetupConcurrency:
    def test_concurrent_same_key_one_wins(self, setup_context):
        barrier = threading.Barrier(2)
        results = []
        results_lock = threading.Lock()

        def worker():
            barrier.wait()
            try:
                response = _call_setup(_payload(), key="idem-concurrent")
                with results_lock:
                    results.append((response.status_code, response.data))
            finally:
                connection.close()

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        assert len(results) == 2
        statuses = sorted(status for status, _ in results)
        assert statuses.count(201) == 1
        assert statuses.count(200) + statuses.count(409) == 1
        assert UserProfile.objects.count() == 1
        assert PlatformStaff.objects.count() == 1
        assert AdminAuditLog.objects.count() == 2
        assert SetupAttempt.objects.count() == 1
        SetupAttempt.objects.all().delete()
        AdminAuditLog.objects.all().delete()
        PlatformStaff.objects.all().delete()
        UserProfile.objects.all().delete()
        SetupState.objects.update(
            is_setup_required=True,
            setup_in_progress=False,
            setup_started_at=None,
            setup_completed_at=None,
            setup_completed_by=None,
        )


# ---------------------------------------------------------------------------
# Status computation
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestSetupStatusData:
    @pytest.fixture(autouse=True)
    def reset_setup_state(self):
        SetupAttempt.objects.all().delete()
        AdminAuditLog.objects.all().delete()
        PlatformStaff.objects.all().delete()
        UserProfile.objects.all().delete()
        state, _ = SetupState.objects.get_or_create(pk=1)
        state.is_setup_required = True
        state.setup_in_progress = False
        state.setup_started_at = None
        state.setup_completed_at = None
        state.setup_completed_by = None
        state.save()

    def test_initial_state_requires_setup(self):
        data = get_status_data()

        assert data["setup_required"] is True
        assert data["setup_completed"] is False
        assert data["setup_state_available"] is True
        assert data["consistent"] is True
        assert data["manual_review_required"] is False
        assert data["attempt_id"] is None

    def test_successful_setup_status(self, setup_context):
        response = _call_setup(_payload(), key="idem-status")
        assert response.status_code == 201

        data = get_status_data()
        assert data["setup_required"] is False
        assert data["setup_completed"] is True
        assert data["consistent"] is True
        assert data["manual_review_required"] is False
        assert data["attempt_status"] == SetupAttemptStatus.COMPLETED

    def test_failed_retryable_attempt_is_reported(self):
        _create_attempt(
            idempotency_key="status-retryable",
            request_hash=_hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME),
            status=SetupAttemptStatus.FAILED,
            retryable=True,
            failure_code="SETUP_COMMIT_FAILED",
        )

        data = get_status_data()
        assert data["setup_required"] is True
        assert data["manual_review_required"] is False
        assert data["attempt_status"] == SetupAttemptStatus.FAILED
        assert data["failure_retryable"] is True

    def test_failed_non_retryable_attempt_requires_manual_review(self):
        _create_attempt(
            idempotency_key="status-manual",
            request_hash=_hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME),
            status=SetupAttemptStatus.FAILED,
            retryable=False,
            failure_code="PROFILE_EMAIL_CONFLICT",
        )

        data = get_status_data()
        assert data["setup_required"] is True
        assert data["manual_review_required"] is True
        assert data["attempt_status"] == SetupAttemptStatus.FAILED
        assert data["failure_retryable"] is False

    def test_missing_setup_state_is_inconsistent(self):
        SetupState.objects.filter(pk=1).delete()

        data = get_status_data()
        assert data["setup_state_available"] is False
        assert data["consistent"] is False
        assert data["manual_review_required"] is True

    def test_in_progress_lease_is_not_stale(self):
        _create_attempt(
            idempotency_key="status-active",
            request_hash=_hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME),
            lease_seconds=60,
        )

        data = get_status_data()
        assert data["setup_in_progress"] is True
        assert data["attempt_stale"] is False

    def test_stale_lease_is_stale(self):
        _create_attempt(
            idempotency_key="status-stale",
            request_hash=_hash_request(VALID_EMAIL, VALID_PASSWORD, VALID_FULL_NAME),
            lease_seconds=-60,
        )

        data = get_status_data()
        assert data["setup_in_progress"] is False
        assert data["attempt_stale"] is True


# ---------------------------------------------------------------------------
# Identity endpoint
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestIdentityMe:
    def _client(self, profile):
        from rest_framework.test import APIClient

        client = APIClient()
        client.force_authenticate(
            user=SupabaseUser(
                profile,
                {"sub": str(profile.auth_user_id), "email": profile.email},
            )
        )
        return client

    def _profile(self, email, auth_user_id=None):
        auth_user_id = auth_user_id or uuid4()
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO auth.users (id) VALUES (%s) ON CONFLICT (id) DO NOTHING",
                [auth_user_id],
            )
        return UserProfile.objects.create(
            auth_user_id=auth_user_id,
            public_id=uuid4(),
            email=email,
            full_name="Identity User",
            account_status=AccountStatus.ACTIVE,
        )

    def test_identity_returns_platform_role_for_staff(self):
        auth_user_id = uuid4()
        profile = self._profile("staff@example.com", auth_user_id)
        PlatformStaff.objects.create(
            auth_user_id=auth_user_id,
            role=PlatformRole.STAFF,
            account_status=AccountStatus.ACTIVE,
            is_active=True,
        )

        response = self._client(profile).get("/api/v1/admin/identity/me/")

        assert response.status_code == 200
        assert response.data["auth_user_id"] == str(auth_user_id)
        assert response.data["platform_role"] == PlatformRole.STAFF
        assert response.data["is_platform_staff"] is True

    def test_identity_returns_no_staff_for_non_staff(self):
        profile = self._profile("noste@example.com")

        response = self._client(profile).get("/api/v1/admin/identity/me/")

        assert response.status_code == 200
        assert response.data["platform_role"] is None
        assert response.data["is_platform_staff"] is False


# ---------------------------------------------------------------------------
# Status endpoint over HTTP
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_status_endpoint_is_public_and_returns_payload(setup_context):
    cache.clear()
    response = APIClient().get("/api/v1/admin/setup/status/")

    assert response.status_code == 200
    assert "setup_required" in response.data