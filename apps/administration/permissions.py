from rest_framework.permissions import BasePermission

from apps.administration.models import PlatformStaff, PlatformRole


def get_platform_staff(request):
    user = getattr(request, "user", None)
    profile = getattr(user, "profile", None) if user else None
    if not profile:
        return None
    if getattr(profile, "account_status", None) != "active":
        return None
    try:
        return PlatformStaff.objects.get(
            auth_user_id=profile.auth_user_id,
            account_status="active",
            is_active=True,
        )
    except PlatformStaff.DoesNotExist:
        return None


class IsPlatformStaff(BasePermission):
    def has_permission(self, request, view):
        return get_platform_staff(request) is not None


class IsExecutive(BasePermission):
    def has_permission(self, request, view):
        staff = get_platform_staff(request)
        return bool(staff and staff.role == PlatformRole.EXECUTIVE)
