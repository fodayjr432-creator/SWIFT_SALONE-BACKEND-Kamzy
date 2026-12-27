from rest_framework.exceptions import PermissionDenied

from apps.organizations.models import CompanyUser

WRITE_ROLES = {"owner", "manager"}
READ_ROLES = {"owner", "manager", "dispatcher", "staff"}


def managed_company_ids(profile, roles=None):
    queryset = CompanyUser.objects.filter(user=profile)
    if roles is not None:
        queryset = queryset.filter(company_role__in=roles)
    return set(queryset.values_list("company_id", flat=True))


def require_company_member(profile, company_id, roles=None):
    membership = CompanyUser.objects.filter(user=profile, company_id=company_id)
    if roles is not None:
        membership = membership.filter(company_role__in=roles)
    return membership.exists()


def require_vehicle_manager(profile, vehicle):
    if not require_company_member(profile, vehicle.company_id, WRITE_ROLES):
        raise PermissionDenied("Fleet manager or owner access required")