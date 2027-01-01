# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from __future__ import annotations

import os
from functools import lru_cache
from uuid import UUID

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from django.core.exceptions import ImproperlyConfigured
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import UserProfile


@lru_cache(maxsize=8)
def _get_jwks_client(jwks_url: str, apikey: str = "") -> jwt.PyJWKClient:
    headers = {}
    if apikey:
        headers["apikey"] = apikey
    return jwt.PyJWKClient(
        jwks_url,
        cache_keys=True,
        cache_jwk_set=True,
        lifespan=300,
        timeout=5,
        headers=headers or None,
    )


def _discover_jwks_uri(supabase_url: str, apikey: str = "") -> str:
    """Discover the authoritative JWKS URI from Supabase OIDC discovery.

    Falls back to the standard /auth/v1/keys path if discovery fails.
    Never exposes the API key in logs or error messages.
    """
    discovery_url = f"{supabase_url}/auth/v1/.well-known/openid-configuration"
    headers = {"apikey": apikey} if apikey else {}
    try:
        resp = requests.get(discovery_url, headers=headers, timeout=5, verify=True)
        if resp.ok:
            oidc = resp.json()
            jwks_uri = oidc.get("jwks_uri")
            if jwks_uri:
                return jwks_uri
    except Exception:
        pass
    return f"{supabase_url}/auth/v1/keys"


class SupabaseUser:
    """Lightweight user object attached to request."""

    def __init__(self, profile: UserProfile, token_payload: dict):
        self.profile = profile
        self.id = profile.auth_user_id
        self.email = profile.email or token_payload.get("email")
        self.token_payload = token_payload
        self.is_authenticated = True
        self.is_anonymous = False

    @property
    def pk(self):
        return self.profile.auth_user_id

    def __str__(self):
        return str(self.email or self.id)


class SupabaseAuthentication(authentication.BaseAuthentication):
    """Authenticate a bearer token using Supabase JWT verification semantics."""

    keyword = "Bearer"

    def authenticate(self, request):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != self.keyword.lower():
            raise AuthenticationFailed("Authorization header must be Bearer <token>")

        token = parts[1]
        supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
        issuer = os.getenv("SUPABASE_JWT_ISSUER") or (
            f"{supabase_url}/auth/v1" if supabase_url else "https://example.supabase.co/auth/v1"
        )
        audience = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated")
        apikey = os.getenv("SUPABASE_ANON_KEY", "") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

        # Discover the authoritative JWKS URI from OIDC, then fall back to
        # the configured SUPABASE_JWKS_URL. The configured URL may point to
        # a deprecated path (e.g. /auth/v1/keys) that returns 404 on some
        # Supabase projects; OIDC discovery always returns the current URI.
        configured_jwks = os.getenv("SUPABASE_JWKS_URL") or (
            f"{supabase_url}/auth/v1/keys" if supabase_url else "https://example.supabase.co/auth/v1/keys"
        )
        discovered_jwks = _discover_jwks_uri(supabase_url, apikey)
        jwks_urls = list(dict.fromkeys([discovered_jwks, configured_jwks]))

        signing_key = None
        last_error = None
        for jwks_url in jwks_urls:
            try:
                signing_key = _get_jwks_client(jwks_url, apikey).get_signing_key_from_jwt(token)
                break
            except Exception as exc:  # try next URL
                last_error = exc
        if signing_key is None:
            raise AuthenticationFailed("Supabase token verification failed") from last_error

        # Determine the JWT signing algorithm from the key type rather than
        # hardcoding RS256. Supabase projects may sign with ES256 (EC keys)
        # or RS256 (RSA keys). PyJWK exposes the cryptography key object;
        # we map its type to the corresponding JWT algorithm.
        if isinstance(signing_key.key, ec.EllipticCurvePublicKey):
            algorithms = ["ES256"]
        elif isinstance(signing_key.key, rsa.RSAPublicKey):
            algorithms = ["RS256"]
        else:
            algorithms = ["ES256", "RS256"]

        try:
            payload = jwt.decode(
                token,
                key=signing_key.key,
                algorithms=algorithms,
                audience=audience,
                issuer=issuer,
                options={"require": ["exp", "aud", "iss"]},
            )
        except Exception as exc:  # pragma: no cover - requires live Supabase config
            raise AuthenticationFailed("Supabase token verification failed") from exc

        if not payload.get("sub"):
            raise AuthenticationFailed("Token is missing required claims")

        sub = payload.get("sub")
        try:
            auth_user_id = UUID(str(sub))
        except Exception as exc:
            raise AuthenticationFailed("Invalid token subject") from exc

        try:
            profile = UserProfile.objects.get(auth_user_id=auth_user_id)
        except UserProfile.DoesNotExist as exc:
            raise AuthenticationFailed("User profile not found") from exc

        if profile.account_status in ("suspended", "closed"):
            raise AuthenticationFailed("Account is not active")

        user = SupabaseUser(profile, payload)
        return (user, payload)
