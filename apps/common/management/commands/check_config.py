from __future__ import annotations

import os
import sys
from urllib.parse import urlsplit

from django.core.management.base import BaseCommand

_PLACEHOLDER_MARKERS = (
    "replace_with",
    "your_",
    "placeholder",
    "change_me",
    "example",
)


def _status(value: str | None, validator) -> str:
    if value is None:
        return "MISSING"
    if value == "":
        return "EMPTY"
    lowered = value.lower()
    if any(marker in lowered for marker in _PLACEHOLDER_MARKERS):
        return "PLACEHOLDER"
    try:
        return validator(value)
    except ValueError:
        return "INVALID_FORMAT"


def _validate_secret(value: str) -> str:
    if len(value) < 32:
        return "INVALID_FORMAT"
    return "CONFIGURED"


def _validate_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname:
        return "INVALID_FORMAT"
    return "CONFIGURED"


def _validate_supabase_key(value: str) -> str:
    # Accept publishable/secret keys and legacy JWT-shaped keys without
    # assuming one fixed format.
    if len(value) < 20:
        return "INVALID_FORMAT"
    return "CONFIGURED"


def _validate_bootstrap(value: str) -> str:
    if len(value) < 32:
        return "INVALID_FORMAT"
    return "CONFIGURED"


class Command(BaseCommand):
    help = "Check required environment configuration without exposing values."

    def handle(self, *args, **options):
        checks = {
            "DJANGO_SECRET_KEY": (_validate_secret, "Django cryptographic signing secret."),
            "SUPABASE_URL": (_validate_url, "Supabase project URL."),
            "SUPABASE_ANON_KEY": (_validate_supabase_key, "Supabase publishable/anon key for JWKS access."),
            "SUPABASE_SERVICE_ROLE_KEY": (_validate_supabase_key, "Privileged Supabase service-role key for server-side provisioning."),
            "ADMIN_SETUP_BOOTSTRAP_TOKEN": (_validate_bootstrap, "One-time bootstrap token for initial administrator setup."),
        }

        failed = False
        self.stdout.write("Configuration diagnostic (values are never displayed):")
        for name, (validator, purpose) in checks.items():
            value = os.getenv(name)
            status = _status(value, validator)
            self.stdout.write(f"  {name}: {status}")
            if status != "CONFIGURED":
                failed = True
                self.stdout.write(f"    Purpose: {purpose}")
                self.stdout.write("    Recovery: set a valid value in .env or the deployment secret store, then restart the application.")

        if failed:
            self.stdout.write(self.style.ERROR("Required configuration is incomplete."))
            sys.exit(1)
        self.stdout.write(self.style.SUCCESS("All required configuration variables are present and well-formed."))
