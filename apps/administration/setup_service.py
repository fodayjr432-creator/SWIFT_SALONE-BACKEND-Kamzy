from __future__ import annotations

import hashlib
import json
import logging
import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

import requests
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.accounts.models import UserProfile
from apps.administration.models import (
    AccountStatus,
    AdminAuditLog,
    PlatformRole,
    PlatformStaff,
    SetupAttempt,
    SetupAttemptStatus,
    SetupState,
)

logger = logging.getLogger("apps.administration.setup")

SETUP_SCOPE = "admin.setup.initial"
SETUP_LEASE_SECONDS = 120
MAX_SETUP_RECOVERY_ATTEMPTS = 3
SUPABASE_TIMEOUT = 10
SETUP_METADATA_KEY = "setup_attempt_id"


class SetupError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        status_code: int = 502,
        attempt_id: int | None = None,
        failure_code: str | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.status_code = status_code
        self.attempt_id = attempt_id
        self.failure_code = failure_code or code


@dataclass
class SetupResult:
    status_code: int
    data: dict[str, Any]
    attempt_id: int | None = None
    replay: bool = False


def _error_result(
    code: str,
    message: str,
    status_code: int,
    *,
    attempt_id: int | None = None,
    failure_code: str | None = None,
    retryable: bool = False,
) -> SetupResult:
    error: dict[str, Any] = {"code": code}
    if failure_code:
        error["failure_code"] = failure_code
    if retryable:
        error["retryable"] = True
    data: dict[str, Any] = {"detail": message, "error": error}
    if attempt_id is not None:
        data["attempt_id"] = attempt_id
    return SetupResult(status_code, data, attempt_id)


def _success_result(
    staff: PlatformStaff,
    profile: UserProfile,
    attempt: SetupAttempt,
    *,
    replay: bool,
) -> SetupResult:
    return SetupResult(
        200 if replay else 201,
        {
            "id": staff.id,
            "role": staff.role,
            "staff_id": staff.id,
            "auth_user_id": str(staff.auth_user_id),
            "profile_id": profile.id,
            "setup_attempt_id": attempt.id,
            "idempotent_replay": replay,
        },
        attempt.id,
        replay=replay,
    )


def _mask_email(email: str) -> str:
    local, sep, domain = email.partition("@")
    if not sep:
        return "***"
    return f"{local[:1]}***@{domain}"


def _hash_request(email: str, password: str, full_name: str) -> str:
    canonical = f"{email}\n{password}\n{full_name}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _validate_credentials(
    email: str,
    password: str,
    password_confirmation: str | None,
    full_name: str,
) -> None:
    if password_confirmation is None:
        raise SetupError(
            "VALIDATION_ERROR",
            "password_confirmation is required",
            status_code=400,
        )
    if password_confirmation != password:
        raise SetupError(
            "VALIDATION_ERROR",
            "passwords do not match",
            status_code=400,
        )
    if len(password) < 12:
        raise SetupError(
            "VALIDATION_ERROR",
            "Password must be at least 12 characters",
            status_code=400,
        )
    if not any(character.isalpha() for character in password) or not any(
        character.isdigit() for character in password
    ):
        raise SetupError(
            "VALIDATION_ERROR",
            "Password must contain at least one letter and one digit",
            status_code=400,
        )
    normalized_full_name = full_name.strip().lower()
    if password.lower() in {
        email,
        email.split("@", 1)[0],
        normalized_full_name,
    }:
        raise SetupError(
            "VALIDATION_ERROR",
            "Password must not be equal to the email, email local part, or full name",
            status_code=400,
        )
    try:
        validate_password(password)
    except DjangoValidationError as exc:
        messages = "; ".join(str(message) for message in exc.messages)
        raise SetupError(
            "VALIDATION_ERROR",
            messages or "Password does not meet the password policy",
            status_code=400,
        ) from exc


def _service_headers(service_key: str) -> dict[str, str]:
    return {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }


def _anon_headers(anon_key: str) -> dict[str, str]:
    return {
        "apikey": anon_key,
        "Authorization": f"Bearer {anon_key}",
        "Content-Type": "application/json",
    }


def _safe_json(response: requests.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _is_already_registered(body: dict[str, Any]) -> bool:
    encoded = json.dumps(body, default=str).lower()
    markers = (
        "already registered",
        "already exists",
        "user already",
        "email_exists",
        "duplicate key",
    )
    return any(marker in encoded for marker in markers)


def _find_supabase_user_by_email(
    service_key: str,
    supabase_url: str,
    email: str,
) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{supabase_url}/auth/v1/admin/users",
            headers=_service_headers(service_key),
            params={"email": email, "per_page": 100},
            timeout=SUPABASE_TIMEOUT,
        )
    except requests.RequestException:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup failed",
            retryable=True,
            status_code=502,
        )
    if not response.ok:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup failed",
            retryable=True,
            status_code=502,
        )
    data = _safe_json(response)
    users = data.get("users")
    if not isinstance(users, list):
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup returned an unexpected response",
            retryable=True,
            status_code=502,
        )
    for user in users:
        if str(user.get("email") or "").lower() == email.lower():
            return user
    return None


def _fetch_supabase_user(
    service_key: str,
    supabase_url: str,
    user_id: str,
) -> dict[str, Any]:
    try:
        response = requests.get(
            f"{supabase_url}/auth/v1/admin/users/{user_id}",
            headers=_service_headers(service_key),
            timeout=SUPABASE_TIMEOUT,
        )
    except requests.RequestException:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup failed",
            retryable=True,
            status_code=502,
        )
    if not response.ok:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup failed",
            retryable=True,
            status_code=502,
        )
    data = _safe_json(response)
    if not data.get("id"):
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Supabase identity lookup returned an unexpected response",
            retryable=True,
            status_code=502,
        )
    return data


def _sign_in(
    anon_key: str,
    supabase_url: str,
    email: str,
    password: str,
) -> dict[str, Any]:
    try:
        response = requests.post(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            headers=_anon_headers(anon_key),
            json={"email": email, "password": password},
            timeout=SUPABASE_TIMEOUT,
        )
    except requests.RequestException:
        raise SetupError(
            "SUPABASE_SIGN_IN_FAILED",
            "Supabase credential verification failed",
            retryable=True,
            status_code=502,
        )
    if response.ok:
        data = _safe_json(response)
        user = data.get("user")
        if not isinstance(user, dict) or not user.get("id"):
            raise SetupError(
                "SUPABASE_SIGN_IN_FAILED",
                "Supabase credential verification returned an unexpected response",
                retryable=True,
                status_code=502,
            )
        return user
    if response.status_code in (401, 403):
        raise SetupError(
            "PASSWORD_MISMATCH",
            "The provided credentials do not match the existing Supabase identity",
            retryable=False,
            status_code=409,
        )
    raise SetupError(
        "SUPABASE_SIGN_IN_FAILED",
        "Supabase credential verification failed",
        retryable=True,
        status_code=502,
    )


def _user_metadata(user: dict[str, Any]) -> dict[str, Any]:
    metadata = user.get("user_metadata")
    if isinstance(metadata, dict):
        return metadata
    raw_metadata = user.get("raw_user_meta_data")
    if isinstance(raw_metadata, dict):
        return raw_metadata
    return {}


def _verify_attempt_identity(
    user: dict[str, Any],
    attempt: SetupAttempt,
) -> None:
    metadata = _user_metadata(user)
    metadata_attempt_id = metadata.get(SETUP_METADATA_KEY)
    if str(metadata_attempt_id) != str(attempt.id):
        raise SetupError(
            "ATTEMPT_METADATA_MISMATCH",
            "Supabase identity does not carry this setup attempt identifier",
            retryable=False,
            status_code=409,
            attempt_id=attempt.id,
            failure_code="ATTEMPT_METADATA_MISMATCH",
        )
    if str(user.get("email") or "").lower() != attempt.email.lower():
        raise SetupError(
            "ATTEMPT_EMAIL_MISMATCH",
            "Supabase identity email does not match this setup attempt",
            retryable=False,
            status_code=409,
            attempt_id=attempt.id,
            failure_code="ATTEMPT_EMAIL_MISMATCH",
        )
    if not user.get("email_confirmed_at"):
        raise SetupError(
            "EXISTING_USER_UNCONFIRMED",
            "Supabase identity is not email-confirmed",
            retryable=False,
            status_code=409,
            attempt_id=attempt.id,
            failure_code="EXISTING_USER_UNCONFIRMED",
        )


def _resolve_supabase_user(
    attempt: SetupAttempt,
    service_key: str,
    anon_key: str,
    supabase_url: str,
    email: str,
    password: str,
) -> dict[str, Any]:
    if not service_key or not supabase_url:
        raise SetupError(
            "CONFIG_ERROR",
            "Supabase service credentials are not configured",
            status_code=503,
            attempt_id=attempt.id,
        )
    if not anon_key:
        raise SetupError(
            "CONFIG_ERROR",
            "Supabase anon key is not configured",
            retryable=True,
            status_code=503,
            attempt_id=attempt.id,
        )

    payload = {
        "email": email,
        "password": password,
        "email_confirm": True,
        "user_metadata": {
            "full_name": attempt.full_name,
            SETUP_METADATA_KEY: str(attempt.id),
        },
    }

    try:
        response = requests.post(
            f"{supabase_url}/auth/v1/admin/users",
            headers=_service_headers(service_key),
            json=payload,
            timeout=SUPABASE_TIMEOUT,
        )
    except requests.RequestException:
        raise SetupError(
            "SUPABASE_REQUEST_FAILED",
            "Supabase identity request failed",
            retryable=True,
            status_code=502,
            attempt_id=attempt.id,
        )

    if response.ok:
        data = _safe_json(response)
        user_id = data.get("id")
        if not user_id:
            raise SetupError(
                "SUPABASE_CREATE_FAILED",
                "Supabase identity creation response was invalid",
                retryable=True,
                status_code=502,
                attempt_id=attempt.id,
            )
        user = _fetch_supabase_user(service_key, supabase_url, str(user_id))
        _verify_attempt_identity(user, attempt)
        return user

    body = _safe_json(response)
    if not _is_already_registered(body):
        logger.warning(
            "Setup Supabase create-user failed: status=%s attempt_id=%s",
            response.status_code,
            attempt.id,
        )
        raise SetupError(
            "SUPABASE_CREATE_FAILED",
            "Supabase administrator identity could not be created",
            retryable=True,
            status_code=502,
            attempt_id=attempt.id,
        )

    existing = _find_supabase_user_by_email(service_key, supabase_url, email)
    if existing is None:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Existing Supabase identity could not be loaded",
            retryable=True,
            status_code=502,
            attempt_id=attempt.id,
        )
    existing_id = str(existing.get("id") or "")
    if not existing_id:
        raise SetupError(
            "SUPABASE_LOOKUP_FAILED",
            "Existing Supabase identity was invalid",
            retryable=True,
            status_code=502,
            attempt_id=attempt.id,
        )

    user = _fetch_supabase_user(service_key, supabase_url, existing_id)
    _verify_attempt_identity(user, attempt)
    signed_in = _sign_in(anon_key, supabase_url, email, password)
    signed_in_id = str(signed_in.get("id") or "")
    if signed_in_id != existing_id:
        raise SetupError(
            "ATTEMPT_METADATA_MISMATCH",
            "Credential verification returned a different Supabase identity",
            retryable=False,
            status_code=409,
            attempt_id=attempt.id,
            failure_code="ATTEMPT_METADATA_MISMATCH",
        )
    return user


def _attempt_is_replayable(attempt: SetupAttempt) -> bool:
    if (
        attempt.status != SetupAttemptStatus.COMPLETED
        or not attempt.staff_id
        or not attempt.profile_id
        or not attempt.auth_user_id
    ):
        return False
    staff = PlatformStaff.objects.filter(
        pk=attempt.staff_id,
        auth_user_id=attempt.auth_user_id,
        role=PlatformRole.EXECUTIVE,
        account_status=AccountStatus.ACTIVE,
        is_active=True,
    ).first()
    profile = UserProfile.objects.filter(
        pk=attempt.profile_id,
        auth_user_id=attempt.auth_user_id,
        account_status=AccountStatus.ACTIVE,
    ).first()
    return staff is not None and profile is not None


def _replay_result(attempt: SetupAttempt) -> SetupResult:
    staff = PlatformStaff.objects.get(pk=attempt.staff_id)
    profile = UserProfile.objects.get(pk=attempt.profile_id)
    return _success_result(staff, profile, attempt, replay=True)


def _mark_attempt_failed(
    attempt_id: int,
    lock_token: str,
    code: str,
    reason: str,
    *,
    retryable: bool,
) -> bool:
    now = timezone.now()
    try:
        with transaction.atomic():
            updated = SetupAttempt.objects.filter(
                pk=attempt_id,
                locked_by=lock_token,
                status=SetupAttemptStatus.IN_PROGRESS,
            ).update(
                status=SetupAttemptStatus.FAILED,
                failure_code=code[:100],
                failure_reason=reason[:2000],
                retryable=retryable,
                lease_expires_at=None,
                locked_by="",
                updated_at=now,
            )
            if updated:
                SetupState.objects.filter(pk=1).update(
                    setup_in_progress=False,
                    version=F("version") + 1,
                    updated_at=now,
                )
        return bool(updated)
    except Exception:
        logger.exception("Failed to record setup attempt failure")
        return False


def _finalize_setup(
    attempt: SetupAttempt,
    lock_token: str,
) -> SetupResult:
    now = timezone.now()
    try:
        with transaction.atomic():
            state = SetupState.objects.select_for_update().get(pk=1)
            attempt = SetupAttempt.objects.select_for_update().get(pk=attempt.pk)
            if attempt.status == SetupAttemptStatus.COMPLETED:
                if _attempt_is_replayable(attempt):
                    return _replay_result(attempt)
                raise SetupError(
                    "AMBIGUOUS_STATE",
                    "Completed setup attempt has missing administrator artifacts",
                    retryable=False,
                    status_code=409,
                    attempt_id=attempt.id,
                    failure_code="AMBIGUOUS_STATE",
                )
            if attempt.locked_by != lock_token or attempt.status != SetupAttemptStatus.IN_PROGRESS:
                raise SetupError(
                    "SETUP_IN_PROGRESS",
                    "Setup attempt is no longer owned by this request",
                    status_code=409,
                    attempt_id=attempt.id,
                )
            if not attempt.auth_user_id:
                raise SetupError(
                    "SETUP_COMMIT_FAILED",
                    "Setup attempt is missing its Supabase identity",
                    retryable=True,
                    status_code=500,
                    attempt_id=attempt.id,
                )
            if not attempt.supabase_email_confirmed_at:
                raise SetupError(
                    "EXISTING_USER_UNCONFIRMED",
                    "Supabase identity is not email-confirmed",
                    retryable=False,
                    status_code=409,
                    attempt_id=attempt.id,
                    failure_code="EXISTING_USER_UNCONFIRMED",
                )
            auth_user_id = (
                attempt.auth_user_id
                if isinstance(attempt.auth_user_id, UUID)
                else UUID(attempt.auth_user_id)
            )
            if PlatformStaff.objects.filter(
                role=PlatformRole.EXECUTIVE,
                account_status=AccountStatus.ACTIVE,
                is_active=True,
            ).exclude(auth_user_id=auth_user_id).exists():
                raise SetupError(
                    "SETUP_COMPLETED",
                    "Another active executive administrator already exists",
                    status_code=409,
                    attempt_id=attempt.id,
                )
            if UserProfile.objects.filter(email__iexact=attempt.email).exclude(
                auth_user_id=auth_user_id
            ).exists():
                raise SetupError(
                    "PROFILE_EMAIL_CONFLICT",
                    "A user profile already uses this email",
                    retryable=False,
                    status_code=409,
                    attempt_id=attempt.id,
                    failure_code="PROFILE_EMAIL_CONFLICT",
                )

            profile = UserProfile.objects.select_for_update().filter(
                auth_user_id=auth_user_id
            ).first()
            if profile is not None:
                if (
                    str(profile.email or "").lower() != attempt.email.lower()
                    or profile.full_name.strip() != attempt.full_name
                ):
                    raise SetupError(
                        "AMBIGUOUS_STATE",
                        "Existing profile identity data conflicts with the setup attempt",
                        retryable=False,
                        status_code=409,
                        attempt_id=attempt.id,
                        failure_code="AMBIGUOUS_STATE",
                    )
                if profile.account_status not in (
                    AccountStatus.PENDING,
                    AccountStatus.ACTIVE,
                ):
                    raise SetupError(
                        "AMBIGUOUS_STATE",
                        "Existing profile is not available for setup recovery",
                        retryable=False,
                        status_code=409,
                        attempt_id=attempt.id,
                        failure_code="AMBIGUOUS_STATE",
                    )
                profile.account_status = AccountStatus.ACTIVE
                profile.email_verified_at = attempt.supabase_email_confirmed_at
                profile.save(
                    update_fields=[
                        "account_status",
                        "email_verified_at",
                        "updated_at",
                    ]
                )
            else:
                profile = UserProfile.objects.create(
                    auth_user_id=auth_user_id,
                    public_id=uuid4(),
                    email=attempt.email,
                    full_name=attempt.full_name,
                    account_status=AccountStatus.ACTIVE,
                    email_verified_at=attempt.supabase_email_confirmed_at,
                )
                AdminAuditLog.objects.create(
                    actor_id=auth_user_id,
                    action="admin.initial_setup.profile",
                    target_type="UserProfile",
                    target_id=str(profile.id),
                    previous_state="",
                    new_state=(
                        f"account_status={profile.account_status};"
                        f"email_verified_at={'set' if profile.email_verified_at else 'unset'}"
                    ),
                    reason="Initial Super Administrator profile provisioning",
                )

            staff = PlatformStaff.objects.select_for_update().filter(
                auth_user_id=auth_user_id
            ).first()
            if staff is not None:
                if staff.role not in (PlatformRole.STAFF, PlatformRole.EXECUTIVE):
                    raise SetupError(
                        "AMBIGUOUS_STATE",
                        "Existing platform staff role conflicts with setup recovery",
                        retryable=False,
                        status_code=409,
                        attempt_id=attempt.id,
                        failure_code="AMBIGUOUS_STATE",
                    )
                staff.role = PlatformRole.EXECUTIVE
                staff.account_status = AccountStatus.ACTIVE
                staff.is_active = True
                staff.approved_by = None
                staff.save(
                    update_fields=[
                        "role",
                        "account_status",
                        "is_active",
                        "approved_by",
                        "updated_at",
                    ]
                )
            else:
                staff = PlatformStaff.objects.create(
                    auth_user_id=auth_user_id,
                    role=PlatformRole.EXECUTIVE,
                    region="",
                    account_status=AccountStatus.ACTIVE,
                    is_active=True,
                    approved_by=None,
                )
                AdminAuditLog.objects.create(
                    actor_id=auth_user_id,
                    action="admin.initial_setup.staff",
                    target_type="PlatformStaff",
                    target_id=str(staff.id),
                    previous_state="",
                    new_state=(
                        f"role={staff.role};"
                        f"status={staff.account_status};"
                        f"is_active={staff.is_active}"
                    ),
                    reason="Initial Super Administrator staff provisioning",
                )
            SetupAttempt.objects.filter(pk=attempt.pk).update(
                status=SetupAttemptStatus.COMPLETED,
                completed_at=now,
                profile_id=profile.id,
                staff_id=staff.id,
                failure_code="",
                failure_reason="",
                retryable=False,
                lease_expires_at=None,
                locked_by="",
                updated_at=now,
            )
            SetupState.objects.filter(pk=1).update(
                is_setup_required=False,
                setup_in_progress=False,
                setup_completed_at=now,
                setup_completed_by=auth_user_id,
                version=F("version") + 1,
                updated_at=now,
            )
            return _success_result(staff, profile, attempt, replay=False)
    except IntegrityError:
        _mark_attempt_failed(
            attempt.pk,
            lock_token,
            "MANUAL_REVIEW_REQUIRED",
            "Database constraint violation during finalization",
            retryable=False,
        )
        return _error_result(
            "MANUAL_REVIEW_REQUIRED",
            "Setup requires manual review due to a database constraint conflict",
            409,
            attempt_id=attempt.pk,
            failure_code="MANUAL_REVIEW_REQUIRED",
        )
    except SetupError as exc:
        _mark_attempt_failed(
            attempt.pk,
            lock_token,
            exc.code,
            exc.message,
            retryable=exc.retryable,
        )
        if exc.retryable:
            return _error_result(
                exc.code,
                exc.message,
                exc.status_code,
                attempt_id=attempt.pk,
                failure_code=exc.code,
                retryable=True,
            )
        return _error_result(
            "MANUAL_REVIEW_REQUIRED",
            "Setup requires manual review; no administrator privileges were granted",
            409,
            attempt_id=attempt.pk,
            failure_code=exc.code,
        )
    except Exception:
        logger.exception("Setup finalization failed")
        _mark_attempt_failed(
            attempt.pk,
            lock_token,
            "SETUP_COMMIT_FAILED",
            "Database commit failed",
            retryable=True,
        )
        return _error_result(
            "COMMIT_FAILED",
            "Setup commit failed; a retry may recover",
            500,
            attempt_id=attempt.pk,
            failure_code="SETUP_COMMIT_FAILED",
            retryable=True,
        )


def _run_setup(
    *,
    email: str,
    password: str,
    full_name: str,
    idempotency_key: str,
    request_hash: str,
    service_key: str,
    anon_key: str,
    supabase_url: str,
    lock_token: str,
) -> SetupResult:
    now = timezone.now()
    lease_until = now + timedelta(seconds=SETUP_LEASE_SECONDS)
    stale_attempt_id: int | None = None

    with transaction.atomic():
        try:
            state = SetupState.objects.select_for_update().get(pk=1)
        except SetupState.DoesNotExist:
            raise SetupError(
                "SETUP_STATE_UNAVAILABLE",
                "Setup state is unavailable; manual review required",
                status_code=503,
            )

        active_exec = PlatformStaff.objects.filter(
            role=PlatformRole.EXECUTIVE,
            account_status=AccountStatus.ACTIVE,
            is_active=True,
        ).first()
        attempt_by_key = SetupAttempt.objects.select_for_update().filter(
            idempotency_key=idempotency_key
        ).first()
        attempt_by_hash = SetupAttempt.objects.select_for_update().filter(
            request_hash=request_hash
        ).first()

        if attempt_by_key and attempt_by_hash and attempt_by_key.pk != attempt_by_hash.pk:
            raise SetupError(
                "AMBIGUOUS_STATE",
                "Setup attempts are associated with multiple request identities",
                retryable=False,
                status_code=409,
                failure_code="AMBIGUOUS_STATE",
            )
        attempt = attempt_by_key or attempt_by_hash

        if attempt is not None and attempt.request_hash != request_hash:
            raise SetupError(
                "IDEMPOTENCY_KEY_REUSED",
                "This idempotency key was used with a different request",
                status_code=409,
                attempt_id=attempt.id,
                failure_code="IDEMPOTENCY_KEY_REUSED",
            )

        if active_exec is not None:
            if attempt is not None and _attempt_is_replayable(attempt):
                return _replay_result(attempt)
            raise SetupError(
                "SETUP_COMPLETED",
                "Setup has already completed",
                status_code=409,
                attempt_id=attempt.id if attempt else None,
            )

        if attempt is None:
            attempt = SetupAttempt.objects.create(
                idempotency_key=idempotency_key,
                scope=SETUP_SCOPE,
                request_hash=request_hash,
                status=SetupAttemptStatus.IN_PROGRESS,
                email=email,
                full_name=full_name,
                locked_by=lock_token,
                lease_expires_at=lease_until,
            )
            SetupState.objects.filter(pk=1).update(
                setup_in_progress=True,
                setup_started_at=state.setup_started_at or now,
                version=F("version") + 1,
                updated_at=now,
            )
        else:
            if attempt.status == SetupAttemptStatus.COMPLETED:
                if _attempt_is_replayable(attempt):
                    return _replay_result(attempt)
                raise SetupError(
                    "AMBIGUOUS_STATE",
                    "Completed setup attempt has missing administrator artifacts",
                    retryable=False,
                    status_code=409,
                    attempt_id=attempt.id,
                    failure_code="AMBIGUOUS_STATE",
                )
            if attempt.status == SetupAttemptStatus.IN_PROGRESS:
                if attempt.lease_expires_at and attempt.lease_expires_at > now:
                    raise SetupError(
                        "SETUP_IN_PROGRESS",
                        "Setup is already in progress",
                        status_code=409,
                        attempt_id=attempt.id,
                    )
                if attempt.recovery_count >= MAX_SETUP_RECOVERY_ATTEMPTS:
                    stale_attempt_id = attempt.id
                else:
                    updated = SetupAttempt.objects.filter(
                        pk=attempt.pk,
                        status=SetupAttemptStatus.IN_PROGRESS,
                    ).filter(
                        Q(lease_expires_at__isnull=True) | Q(lease_expires_at__lt=now)
                    ).update(
                        locked_by=lock_token,
                        lease_expires_at=lease_until,
                        recovery_count=F("recovery_count") + 1,
                        updated_at=now,
                    )
                    if not updated:
                        raise SetupError(
                            "SETUP_IN_PROGRESS",
                            "Setup is already in progress",
                            status_code=409,
                            attempt_id=attempt.id,
                        )
                    attempt.refresh_from_db()
            elif attempt.status == SetupAttemptStatus.FAILED:
                if not attempt.retryable:
                    raise SetupError(
                        "MANUAL_REVIEW_REQUIRED",
                        "A previous setup attempt requires manual review",
                        retryable=False,
                        status_code=409,
                        attempt_id=attempt.id,
                        failure_code=attempt.failure_code,
                    )
                updated = SetupAttempt.objects.filter(
                    pk=attempt.pk,
                    status=SetupAttemptStatus.FAILED,
                ).update(
                    status=SetupAttemptStatus.IN_PROGRESS,
                    locked_by=lock_token,
                    lease_expires_at=lease_until,
                    recovery_count=F("recovery_count") + 1,
                    failure_code="",
                    failure_reason="",
                    updated_at=now,
                )
                if not updated:
                    raise SetupError(
                        "SETUP_IN_PROGRESS",
                        "Setup is already in progress",
                        status_code=409,
                        attempt_id=attempt.id,
                    )
                attempt.refresh_from_db()

    if stale_attempt_id is not None:
        SetupAttempt.objects.filter(pk=stale_attempt_id).update(
            status=SetupAttemptStatus.FAILED,
            failure_code="STALE_ATTEMPT_EXPIRED",
            failure_reason="Setup attempt exceeded the bounded stale-lock recovery limit",
            retryable=False,
            lease_expires_at=None,
            locked_by="",
            updated_at=timezone.now(),
        )
        SetupState.objects.filter(pk=1).update(
            setup_in_progress=False,
            version=F("version") + 1,
            updated_at=timezone.now(),
        )
        raise SetupError(
            "STALE_ATTEMPT_EXPIRED",
            "Stale setup attempt requires manual review",
            retryable=False,
            status_code=409,
            attempt_id=stale_attempt_id,
            failure_code="STALE_ATTEMPT_EXPIRED",
        )

    try:
        supabase_user = _resolve_supabase_user(
            attempt,
            service_key,
            anon_key,
            supabase_url,
            email,
            password,
        )
    except SetupError as exc:
        _mark_attempt_failed(
            attempt.id,
            lock_token,
            exc.code,
            exc.message,
            retryable=exc.retryable,
        )
        if exc.retryable:
            return _error_result(
                exc.code,
                exc.message,
                exc.status_code,
                attempt_id=attempt.id,
                failure_code=exc.code,
                retryable=True,
            )
        return _error_result(
            "MANUAL_REVIEW_REQUIRED",
            "Setup requires manual review; no administrator privileges were granted",
            409,
            attempt_id=attempt.id,
            failure_code=exc.code,
        )

    updated = SetupAttempt.objects.filter(
        pk=attempt.id,
        locked_by=lock_token,
        status=SetupAttemptStatus.IN_PROGRESS,
    ).update(
        auth_user_id=supabase_user["id"],
        supabase_email_confirmed_at=supabase_user.get("email_confirmed_at"),
        updated_at=timezone.now(),
    )
    if not updated:
        return _error_result(
            "SETUP_IN_PROGRESS",
            "Setup attempt was taken over by another request",
            status_code=409,
            attempt_id=attempt.id,
        )
    attempt.refresh_from_db()
    return _finalize_setup(attempt, lock_token)


def get_status_data() -> dict[str, Any]:
    state = SetupState.objects.filter(pk=1).first()
    active_exec = PlatformStaff.objects.filter(
        role=PlatformRole.EXECUTIVE,
        account_status=AccountStatus.ACTIVE,
        is_active=True,
    ).first()
    profile_exists = (
        UserProfile.objects.filter(auth_user_id=active_exec.auth_user_id).exists()
        if active_exec is not None
        else False
    )
    artifacts_complete = active_exec is not None and profile_exists
    lock_released = bool(state is not None and not state.is_setup_required)
    consistent = (lock_released == artifacts_complete) if state is not None else False
    setup_required = False if state is None or lock_released else not artifacts_complete
    manual_review = state is None

    completed_attempt = (
        SetupAttempt.objects.filter(status=SetupAttemptStatus.COMPLETED)
        .order_by("-completed_at")
        .first()
    )
    if active_exec is None and completed_attempt is not None and not _attempt_is_replayable(completed_attempt):
        manual_review = True
        setup_required = False
        consistent = False

    attempt = (
        SetupAttempt.objects.filter(status=SetupAttemptStatus.IN_PROGRESS)
        .order_by("-started_at")
        .first()
    )
    if attempt is None:
        attempt = completed_attempt
    stale = False
    if attempt is None:
        attempt = (
            SetupAttempt.objects.filter(status=SetupAttemptStatus.FAILED)
            .order_by("-updated_at")
            .first()
        )
    if attempt is not None and attempt.status == SetupAttemptStatus.IN_PROGRESS:
        stale = bool(
            attempt.lease_expires_at is None
            or attempt.lease_expires_at <= timezone.now()
        )
        if stale:
            manual_review = True

    data: dict[str, Any] = {
        "setup_required": setup_required,
        "setup_completed": artifacts_complete,
        "consistent": consistent,
        "setup_state_available": state is not None,
        "setup_in_progress": bool(attempt is not None and attempt.status == SetupAttemptStatus.IN_PROGRESS and not stale),
        "attempt_id": attempt.id if attempt is not None else None,
        "attempt_status": attempt.status if attempt is not None else None,
        "attempt_stale": stale,
        "manual_review_required": manual_review,
    }
    if attempt is not None and attempt.status == SetupAttemptStatus.FAILED:
        data["failure_code"] = attempt.failure_code
        data["failure_retryable"] = attempt.retryable
        if not attempt.retryable:
            manual_review = True
    if not consistent:
        manual_review = True
    data["manual_review_required"] = manual_review
    return data


def initialize_setup(
    *,
    email: str,
    password: str,
    password_confirmation: str | None,
    full_name: str,
    idempotency_key: str | None,
    service_key: str,
    anon_key: str,
    supabase_url: str,
) -> SetupResult:
    try:
        if (
            not isinstance(email, str)
            or not isinstance(password, str)
            or not isinstance(full_name, str)
            or (password_confirmation is not None and not isinstance(password_confirmation, str))
            or (idempotency_key is not None and not isinstance(idempotency_key, str))
        ):
            raise SetupError("VALIDATION_ERROR", "Invalid request payload", status_code=400)
        normalized_email = (email or "").strip().lower()
        normalized_full_name = (full_name or "").strip()
        if not normalized_email or not password or not normalized_full_name:
            raise SetupError(
                "VALIDATION_ERROR",
                "email, password, full_name and password_confirmation are required",
                status_code=400,
            )
        if len(normalized_email) > 254:
            raise SetupError(
                "VALIDATION_ERROR",
                "Email is too long",
                status_code=400,
            )
        if len(normalized_full_name) > 160:
            raise SetupError(
                "VALIDATION_ERROR",
                "Full name is too long",
                status_code=400,
            )
        try:
            validate_email(normalized_email)
        except DjangoValidationError as exc:
            raise SetupError(
                "VALIDATION_ERROR",
                "Invalid email format",
                status_code=400,
            ) from exc

        _validate_credentials(
            normalized_email,
            password,
            password_confirmation,
            normalized_full_name,
        )

        if not service_key.strip() or not anon_key.strip() or not supabase_url.strip():
            return _error_result(
                "CONFIG_ERROR",
                "Supabase service credentials are not configured",
                503,
            )

        request_hash = _hash_request(normalized_email, password, normalized_full_name)
        if idempotency_key is not None:
            key = idempotency_key.strip()
            if not key or len(key) > 160 or any(ord(character) < 32 for character in key):
                raise SetupError(
                    "VALIDATION_ERROR",
                    "Invalid Idempotency-Key",
                    status_code=400,
                )
        else:
            key = request_hash

        lock_token = secrets.token_urlsafe(24)
        return _run_setup(
            email=normalized_email,
            password=password,
            full_name=normalized_full_name,
            idempotency_key=key,
            request_hash=request_hash,
            service_key=service_key,
            anon_key=anon_key,
            supabase_url=supabase_url.rstrip("/"),
            lock_token=lock_token,
        )
    except SetupError as exc:
        manual_review_codes = {
            "ATTEMPT_METADATA_MISMATCH",
            "ATTEMPT_EMAIL_MISMATCH",
            "EXISTING_USER_UNCONFIRMED",
            "PASSWORD_MISMATCH",
            "PROFILE_EMAIL_CONFLICT",
            "AMBIGUOUS_STATE",
            "EXISTING_STAFF_CONFLICT",
            "STALE_ATTEMPT_EXPIRED",
        }
        if not exc.retryable and exc.code in manual_review_codes:
            return _error_result(
                "MANUAL_REVIEW_REQUIRED",
                "Setup requires manual review; no administrator privileges were granted",
                409,
                attempt_id=exc.attempt_id,
                failure_code=exc.failure_code,
            )
        return _error_result(
            exc.code,
            exc.message,
            exc.status_code,
            attempt_id=exc.attempt_id,
            failure_code=exc.failure_code,
            retryable=exc.retryable,
        )