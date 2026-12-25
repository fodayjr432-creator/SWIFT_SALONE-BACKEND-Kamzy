from types import SimpleNamespace
from unittest.mock import patch

import jwt
from django.test import SimpleTestCase

from apps.common.authentication import SupabaseAuthentication


def _make_token(payload=None, header=None):
    header = header or {"alg": "none", "typ": "JWT"}
    payload = payload or {}
    return jwt.encode(payload, key="", algorithm="none", headers=header)


class SupabaseAuthHeaderTests(SimpleTestCase):
    def setUp(self):
        self.authentication = SupabaseAuthentication()

    def _make_request(self, header_value=None):
        request = SimpleNamespace(headers={})
        if header_value is not None:
            request.headers["Authorization"] = header_value
        return request

    def test_no_authorization_header_returns_none(self):
        request = self._make_request()
        self.assertIsNone(self.authentication.authenticate(request))

    def test_missing_bearer_keyword_raises(self):
        request = self._make_request("Token abc123")
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)

    def test_malformed_token_header_raises(self):
        request = self._make_request("Bearer")
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)

    def test_malformed_token_header_three_parts_raises(self):
        request = self._make_request("Bearer a b")
        with self.assertRaisesMessage(Exception, "Authorization header must be Bearer"):
            self.authentication.authenticate(request)

    def test_token_without_subject_claim_raises(self):
        token = _make_token({"email": "user@example.com"})
        request = self._make_request(f"Bearer {token}")
        with self.assertRaisesMessage(Exception, "Token is missing required claims"):
            self.authentication.authenticate(request)

    @patch("apps.common.authentication.jwt.PyJWKClient")
    @patch("apps.common.authentication.jwt.decode")
    def test_invalid_token_subject_raises(self, mock_decode, mock_jwks_client):
        mock_jwks_client.return_value.get_signing_key_from_jwt.return_value.key = "public-key"
        mock_decode.return_value = {
            "sub": "not-a-uuid",
            "exp": 9999999999,
            "aud": "authenticated",
            "iss": "https://x.supabase.co/auth/v1",
        }
        request = self._make_request("Bearer some.token.value")
        with self.assertRaisesMessage(Exception, "Invalid token subject"):
            self.authentication.authenticate(request)
