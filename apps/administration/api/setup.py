import logging
import os
import secrets

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.administration.models import PlatformStaff
from apps.administration.setup_service import get_status_data, initialize_setup
from apps.common.permissions import IsSupabaseAuthenticated, IsActiveAccount
from apps.common.throttling import SetupAnonRateThrottle, SetupUserRateThrottle

logger = logging.getLogger("apps.administration")


class SetupStatusView(APIView):
    permission_classes = []
    throttle_classes = [SetupAnonRateThrottle, SetupUserRateThrottle]

    def get(self, request):
        return Response(get_status_data())


class InitialAdministratorView(APIView):
    permission_classes = []
    throttle_classes = [SetupAnonRateThrottle, SetupUserRateThrottle]

    def post(self, request):
        bootstrap_response = self._require_bootstrap_authorization(request)
        if bootstrap_response is not None:
            return bootstrap_response

        result = initialize_setup(
            email=request.data.get("email"),
            password=request.data.get("password"),
            password_confirmation=request.data.get("password_confirmation"),
            full_name=request.data.get("full_name", ""),
            idempotency_key=request.headers.get("Idempotency-Key"),
            service_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip(),
            anon_key=os.getenv("SUPABASE_ANON_KEY", "").strip(),
            supabase_url=os.getenv("SUPABASE_URL", ""),
        )
        return Response(result.data, status=result.status_code)

    def _require_bootstrap_authorization(self, request):
        bootstrap_token = os.getenv("ADMIN_SETUP_BOOTSTRAP_TOKEN", "").strip()
        if not bootstrap_token:
            return Response(
                {
                    "detail": "Server is not configured for initial setup",
                    "error": {"code": "CONFIG_ERROR"},
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        provided = request.headers.get("X-Bootstrap-Token", "")
        if not provided:
            logger.warning("Setup bootstrap authorization missing")
            return Response(
                {
                    "detail": "Bootstrap authorization required",
                    "error": {"code": "UNAUTHORIZED"},
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not secrets.compare_digest(str(provided), bootstrap_token):
            logger.warning("Setup bootstrap authorization failed")
            return Response(
                {
                    "detail": "Invalid bootstrap authorization",
                    "error": {"code": "UNAUTHORIZED"},
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return None


class IdentityMeView(APIView):
    permission_classes = [IsSupabaseAuthenticated, IsActiveAccount]

    def get(self, request):
        staff = None
        try:
            staff = PlatformStaff.objects.get(
                auth_user_id=request.user.profile.auth_user_id,
                is_active=True,
            )
        except PlatformStaff.DoesNotExist:
            staff = None
        return Response(
            {
                "auth_user_id": str(request.user.profile.auth_user_id),
                "platform_role": getattr(staff, "role", None),
                "is_platform_staff": staff is not None,
            }
        )