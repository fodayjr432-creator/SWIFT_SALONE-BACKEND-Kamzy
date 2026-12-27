# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from __future__ import annotations

import os
from functools import lru_cache
from uuid import UUID

import jwt
from django.core.exceptions import ImproperlyConfigured
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import UserProfile


@lru_cache(maxsize=8)
def _get_jwks_client(jwks_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(
        jwks_url,
        cache_keys=True,
        cache_jwk_set=True,
        lifespan=300,
        timeout=5,
    )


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
        jwks_url = os.getenv("SUPABASE_JWKS_URL") or (
            f"{supabase_url}/auth/v1/keys" if supabase_url else "https://example.supabase.co/auth/v1/keys"
        )
        issuer = os.getenv("SUPABASE_JWT_ISSUER") or (
            f"{supabase_url}/auth/v1" if supabase_url else "https://example.supabase.co/auth/v1"
        )
        audience = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated")

        try:
            signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                key=signing_key.key,
                algorithms=["RS256"],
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
