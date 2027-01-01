from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import jwt
import pytest
from django.test import SimpleTestCase
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory
from rest_framework.throttling import UserRateThrottle

from apps.common import authentication
from apps.common.authentication import SupabaseAuthentication, SupabaseUser
from apps.accounts.models import UserProfile


@pytest.fixture(autouse=True)
def clear_jwks_client_cache():
    authentication._get_jwks_client.cache_clear()
    yield
    authentication._get_jwks_client.cache_clear()


def _make_token(payload=None, header=None):
    header = header or {"alg": "none", "typ": "JWT"}
    payload = payload or {}
    return jwt.encode(payload, key="", algorithm="none", headers=header)


def _request(header_value=None):
    request = APIRequestFactory().get(
        "/api/v1/health/",
        HTTP_AUTHORIZATION=header_value or "",
    )
    return Request(request)


class SupabaseAuthHeaderTests(SimpleTestCase):
    def setUp(self):
        self.authentication = SupabaseAuthentication()

    def test_no_authorization_header_returns_none(self):
        request = SimpleNamespace(headers={})
        self.assertIsNone(self.authentication.authenticate(request))

    def test_missing_bearer_keyword_raises(self):
        request = SimpleNamespace(headers={"Authorization": "Token abc123"})
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)

    def test_malformed_token_header_raises(self):
        request = SimpleNamespace(headers={"Authorization": "Bearer"})
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)

    def test_malformed_token_header_three_parts_raises(self):
        request = SimpleNamespace(headers={"Authorization": "Bearer a b"})
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)


class SupabaseTokenVerificationTests(SimpleTestCase):
    def setUp(self):
        self.authentication = SupabaseAuthentication()

    def test_token_without_subject_claim_raises(self):
        token = _make_token({"email": "user@example.com"})
        request = SimpleNamespace(headers={"Authorization": f"Bearer {token}"})

        with patch.object(authentication, "_get_jwks_client") as get_client, patch.object(
            authentication.jwt,
            "decode",
            return_value={
                "exp": 9999999999,
                "aud": "authenticated",
                "iss": "https://x.supabase.co/auth/v1",
            },
        ) as decode:
            with self.assertRaisesMessage(Exception, "Token is missing required claims"):
                self.authentication.authenticate(request)

        decode.assert_called_once()
        get_client.assert_called_once()

    def test_invalid_token_subject_raises(self):
        token = _make_token({"sub": "not-a-uuid"})
        request = SimpleNamespace(headers={"Authorization": f"Bearer {token}"})

        with patch.object(authentication, "_get_jwks_client"), patch.object(
            authentication.jwt,
            "decode",
            return_value={
                "sub": "not-a-uuid",
                "exp": 9999999999,
                "aud": "authenticated",
                "iss": "https://x.supabase.co/auth/v1",
            },
        ):
            with self.assertRaisesMessage(Exception, "Invalid token subject"):
                self.authentication.authenticate(request)

    def test_valid_token_uses_single_verification_and_resolves_profile(self):
        auth_user_id = uuid4()
        profile = SimpleNamespace(
            auth_user_id=auth_user_id,
            email="user@example.com",
            account_status="active",
        )
        token = _make_token({"sub": str(auth_user_id)})
        request = SimpleNamespace(headers={"Authorization": f"Bearer {token}"})

        with patch.object(authentication, "_get_jwks_client") as get_client, patch.object(
            authentication.jwt,
            "decode",
            return_value={
                "sub": str(auth_user_id),
                "exp": 9999999999,
                "aud": "authenticated",
                "iss": "https://x.supabase.co/auth/v1",
            },
        ) as decode, patch.object(
            UserProfile.objects, "get", return_value=profile
        ) as get_profile:
            user, payload = self.authentication.authenticate(request)

        self.assertEqual(user.pk, auth_user_id)
        self.assertEqual(user.email, "user@example.com")
        self.assertEqual(payload["sub"], str(auth_user_id))
        decode.assert_called_once()
        get_client.assert_called_once()
        get_profile.assert_called_once()

    def test_jwks_client_is_cached_per_url(self):
        with patch.object(authentication.jwt, "PyJWKClient", return_value="client") as client_cls:
            first = authentication._get_jwks_client("https://jwks.example")
            second = authentication._get_jwks_client("https://jwks.example")

        self.assertEqual(first, "client")
        self.assertEqual(first, second)
        client_cls.assert_called_once()

    def test_jwks_client_uses_short_timeout_and_caching(self):
        with patch.object(authentication.jwt, "PyJWKClient") as client_cls:
            authentication._get_jwks_client("https://jwks.example")

        _, kwargs = client_cls.call_args
        self.assertEqual(kwargs["timeout"], 5)
        self.assertTrue(kwargs["cache_keys"])
        self.assertTrue(kwargs["cache_jwk_set"])

    def test_verification_uses_signing_key_algorithm_and_required_claims(self):
        auth_user_id = uuid4()
        profile = SimpleNamespace(
            auth_user_id=auth_user_id,
            email="user@example.com",
            account_status="active",
        )
        token = _make_token({"sub": str(auth_user_id)})
        request = SimpleNamespace(headers={"Authorization": f"Bearer {token}"})

        from cryptography.hazmat.primitives.asymmetric import ec as _ec
        from cryptography.hazmat.backends import default_backend as _db

        mock_client = patch.object(authentication, "_get_jwks_client").start()
        mock_signing_key = mock_client.return_value.get_signing_key_from_jwt.return_value
        mock_signing_key.key = _ec.generate_private_key(_ec.SECP256R1(), _db()).public_key()
        try:
            with patch.object(
                authentication.jwt,
                "decode",
                return_value={
                    "sub": str(auth_user_id),
                    "exp": 9999999999,
                    "aud": "authenticated",
                    "iss": "https://x.supabase.co/auth/v1",
                },
            ) as decode, patch.object(
                UserProfile.objects, "get", return_value=profile
            ):
                self.authentication.authenticate(request)

            _, kwargs = decode.call_args
            self.assertEqual(kwargs["algorithms"], ["ES256"])
            self.assertEqual(
                kwargs["options"]["require"],
                ["exp", "aud", "iss"],
            )
        finally:
            patch.stopall()


def test_supabase_user_pk_is_used_by_drf_user_throttle():
    auth_user_id = uuid4()
    profile = SimpleNamespace(
        auth_user_id=auth_user_id,
        email="driver@example.com",
        account_status="active",
    )
    user = SupabaseUser(profile, {"sub": str(auth_user_id), "email": "driver@example.com"})

    request = _request("Bearer token")
    request.user = user

    key = UserRateThrottle().get_cache_key(request, None)

    assert key is not None
    assert str(auth_user_id) in key