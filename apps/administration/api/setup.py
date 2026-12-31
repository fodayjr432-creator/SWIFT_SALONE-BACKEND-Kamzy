import logging
import os
import secrets
from uuid import UUID

import requests
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.common.permissions import IsSupabaseAuthenticated, IsActiveAccount
from apps.common.throttling import SetupAnonRateThrottle, SetupUserRateThrottle
from apps.administration.models import (
    AccountStatus,
    AdminAuditLog,
    PlatformRole,
    PlatformStaff,
    SetupState,
)

logger = logging.getLogger("apps.administration")


class SetupStatusView(APIView):
    permission_classes = []
    throttle_classes = [SetupAnonRateThrottle, SetupUserRateThrottle]

    def get(self, request):
        required = not PlatformStaff.objects.filter(role=PlatformRole.EXECUTIVE, account_status=AccountStatus.ACTIVE).exists()
        return Response({"setup_required": required})


class InitialAdministratorView(APIView):
    permission_classes = []
    throttle_classes = [SetupAnonRateThrottle, SetupUserRateThrottle]

    def post(self, request):
        if PlatformStaff.objects.filter(
            role=PlatformRole.EXECUTIVE, account_status=AccountStatus.ACTIVE
        ).exists():
            return Response(
                {"detail": "Setup already completed", "error": {"message": "Setup already completed", "code": "SETUP_COMPLETED"}},
                status=status.HTTP_409_CONFLICT,
            )

        bootstrap_response = self._require_bootstrap_authorization(request)
        if bootstrap_response is not None:
            return bootstrap_response

        email = request.data.get("email")
        password = request.data.get("password")
        full_name = request.data.get("full_name", "")
        if not email or not password:
            return Response(
                {"detail": "email and password required", "error": {"message": "email and password required", "code": "VALIDATION_ERROR"}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {"detail": "Invalid email format", "error": {"message": "Invalid email format", "code": "VALIDATION_ERROR"}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(password) < 8:
            return Response(
                {"detail": "Password must be at least 8 characters", "error": {"message": "Password must be at least 8 characters", "code": "VALIDATION_ERROR"}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
        if not service_key or not supabase_url:
            return Response(
                {"detail": "Supabase service credentials not configured", "error": {"message": "Supabase service credentials not configured", "code": "CONFIG_ERROR"}},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        with transaction.atomic():
            setup_state, _created = SetupState.objects.select_for_update().get_or_create(
                pk=1,
                defaults={
                    "is_setup_required": True,
                    "setup_in_progress": True,
                    "setup_started_at": timezone.now(),
                    "version": 1,
                },
            )
            if not _created:
                if not setup_state.is_setup_required:
                    return Response(
                        {"detail": "Setup already completed", "error": {"message": "Setup already completed", "code": "SETUP_COMPLETED"}},
                        status=status.HTTP_409_CONFLICT,
                    )
                if setup_state.setup_in_progress:
                    return Response(
                        {"detail": "Setup already in progress", "error": {"message": "Setup already in progress", "code": "SETUP_IN_PROGRESS"}},
                        status=status.HTTP_409_CONFLICT,
                    )
                setup_state.setup_in_progress = True
                setup_state.setup_started_at = timezone.now()
                setup_state.version += 1
                setup_state.save()

        supabase_user_id = self._provision_supabase_user(
            service_key, supabase_url, email, password, full_name
        )
        if supabase_user_id is None:
            self._release_setup_slot()
            return Response(
                {"detail": "Supabase provisioning failed", "error": {"message": "Supabase provisioning failed", "code": "PROVISIONING_FAILED"}},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            auth_user_id = UUID(str(supabase_user_id))
        except (ValueError, TypeError):
            self._release_setup_slot()
            return Response(
                {"detail": "Invalid Supabase user ID", "error": {"message": "Invalid Supabase user ID", "code": "PROVISIONING_FAILED"}},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            with transaction.atomic():
                setup_state = SetupState.objects.select_for_update().get(pk=1)
                if not setup_state.is_setup_required:
                    return Response(
                        {"detail": "Setup already completed", "error": {"message": "Setup already completed", "code": "SETUP_COMPLETED"}},
                        status=status.HTTP_409_CONFLICT,
                    )
                existing_staff = PlatformStaff.objects.filter(
                    auth_user_id=auth_user_id
                ).first()
                if existing_staff:
                    staff = existing_staff
                    changed = False
                    if staff.role != PlatformRole.EXECUTIVE:
                        staff.role = PlatformRole.EXECUTIVE
                        changed = True
                    if staff.account_status != AccountStatus.ACTIVE:
                        staff.account_status = AccountStatus.ACTIVE
                        changed = True
                    if not staff.is_active:
                        staff.is_active = True
                        changed = True
                    if changed:
                        staff.save()
                else:
                    staff = PlatformStaff.objects.create(
                        auth_user_id=auth_user_id,
                        role=PlatformRole.EXECUTIVE,
                        account_status=AccountStatus.ACTIVE,
                        is_active=True,
                    )
                AdminAuditLog.objects.create(
                    actor_id=auth_user_id,
                    action="admin.initial_setup",
                    target_type="PlatformStaff",
                    target_id=str(staff.id),
                    previous_state="",
                    new_state=(
                        f"role={staff.role},status={staff.account_status},"
                        f"is_active={staff.is_active}"
                    ),
                    reason="Initial Super Administrator provisioning",
                )
                setup_state.is_setup_required = False
                setup_state.setup_in_progress = False
                setup_state.setup_completed_at = timezone.now()
                setup_state.setup_completed_by = auth_user_id
                setup_state.version += 1
                setup_state.save()
        except Exception as exc:
            logger.error("Setup commit failed: %s", exc)
            self._release_setup_slot()
            return Response(
                {
                    "detail": "Setup commit failed. A Supabase account may exist; "
                    "retrying will link to it.",
                    "error": {"message": "Setup commit failed. A Supabase account may exist; retrying will link to it.", "code": "COMMIT_FAILED"},
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {"id": staff.id, "role": staff.role},
            status=status.HTTP_201_CREATED,
        )

    def _require_bootstrap_authorization(self, request):
        """Require the owner-only bootstrap credential before provisioning.

        Returns a Response when authorization fails, or None when the request
        is authorized to proceed. The bootstrap credential is read exclusively
        from backend environment configuration and is never accepted from the
        frontend except as the single one-time bearer token on this request.
        After successful setup, the permanent setup lock
        (SetupState.is_setup_required=False) invalidates this path, so the
        bootstrap credential can only ever create the first administrator.
        """
        bootstrap_token = os.getenv("ADMIN_SETUP_BOOTSTRAP_TOKEN", "").strip()
        if not bootstrap_token:
            return Response(
                {"detail": "Server is not configured for initial setup", "error": {"message": "Server is not configured for initial setup", "code": "CONFIG_ERROR"}},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        provided = (
            request.headers.get("X-Bootstrap-Token")
            or request.data.get("bootstrap_token")
            or ""
        )
        if not provided:
            return Response(
                {"detail": "Bootstrap authorization required", "error": {"message": "Bootstrap authorization required", "code": "UNAUTHORIZED"}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not secrets.compare_digest(str(provided), bootstrap_token):
            return Response(
                {"detail": "Invalid bootstrap authorization", "error": {"message": "Invalid bootstrap authorization", "code": "UNAUTHORIZED"}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return None

    # ------------------------------------------------------------------
    # Supabase provisioning helpers
    # ------------------------------------------------------------------

    def _provision_supabase_user(
        self, service_key, supabase_url, email, password, full_name
    ):
        """Call Supabase admin API to create a user.

        Returns the Supabase user ID (str) on success, or None on failure.
        Handles the "user already exists" case by looking up the existing user.
        Never logs the password or service role key.
        """
        create_headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "email": email,
            "password": password,
            "email_confirm": True,
            "user_metadata": {"full_name": full_name},
        }

        try:
            resp = requests.post(
                f"{supabase_url}/auth/v1/admin/users",
                headers=create_headers,
                json=payload,
                timeout=10,
            )
        except requests.RequestException as exc:
            logger.error("Supabase create-user request error: %s", exc)
            return None

        if resp.status_code == 400:
            error_body = self._safe_json(resp)
            error_msg = ""
            if isinstance(error_body, dict):
                error_inner = error_body.get("error", {})
                if isinstance(error_inner, dict):
                    error_msg = str(error_inner.get("msg", ""))
                else:
                    error_msg = str(error_inner)
            if "already registered" in error_msg.lower() or "already exists" in error_msg.lower():
                return self._lookup_supabase_user_by_email(
                    service_key, supabase_url, email
                )
            logger.warning("Supabase create-user returned 400: %s", error_msg)
            return None

        if not resp.ok:
            logger.warning("Supabase create-user returned %s", resp.status_code)
            return None

        try:
            data = resp.json()
        except ValueError:
            logger.error("Supabase create-user returned invalid JSON")
            return None

        user_id = data.get("id")
        if not user_id:
            logger.error("Supabase create-user response missing user id")
            return None

        return str(user_id)

    def _lookup_supabase_user_by_email(self, service_key, supabase_url, email):
        """Look up an existing Supabase user by email.

        Returns the user ID (str) or None if not found.
        """
        lookup_headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
        }
        try:
            resp = requests.get(
                f"{supabase_url}/auth/v1/admin/users",
                headers=lookup_headers,
                params={"email": email},
                timeout=10,
            )
        except requests.RequestException as exc:
            logger.error("Supabase lookup request error: %s", exc)
            return None

        if not resp.ok:
            logger.warning("Supabase lookup returned %s", resp.status_code)
            return None

        try:
            data = resp.json()
        except ValueError:
            logger.error("Supabase lookup returned invalid JSON")
            return None

        users = data.get("users", []) if isinstance(data, dict) else []
        if not users:
            return None

        user_id = users[0].get("id")
        if not user_id:
            return None
        return str(user_id)

    @staticmethod
    def _safe_json(response):
        try:
            return response.json()
        except ValueError:
            return {}

    def _release_setup_slot(self):
        """Release the in-progress flag to allow safe retries.

        Best-effort; never raises.
        """
        try:
            setup_state = SetupState.objects.get(pk=1)
            setup_state.setup_in_progress = False
            setup_state.setup_started_at = None
            setup_state.version += 1
            setup_state.save()
        except Exception:
            logger.debug("Failed to release setup slot", exc_info=True)


class IdentityMeView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get(self, request):
        staff = None
        try:
            staff = PlatformStaff.objects.get(auth_user_id=request.user.profile.auth_user_id, is_active=True)
        except PlatformStaff.DoesNotExist:
            staff = None
        return Response({"auth_user_id": str(request.user.profile.auth_user_id), "platform_role": getattr(staff, "role", None), "is_platform_staff": staff is not None})