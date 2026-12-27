# Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.
# Swift Salone Backend - Proprietary and Confidential. See LICENSE.
from rest_framework.permissions import BasePermission


class IsSupabaseAuthenticated(BasePermission):
    message = "Authentication required via Supabase token."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(user and getattr(user, "is_authenticated", False) and getattr(user, "profile", None))


class IsActiveAccount(BasePermission):
    message = "Account is not active."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return getattr(profile, "account_status", None) == "active"


class IsCustomer(BasePermission):
    message = "Customer access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return hasattr(profile, "customer_profile") and profile.customer_profile is not None


class IsDriver(BasePermission):
    message = "Driver access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return hasattr(profile, "driver_profile") and profile.driver_profile is not None


class IsCompanyMember(BasePermission):
    message = "Company membership required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return profile.company_memberships.exists()


class IsFleetManager(BasePermission):
    message = "Fleet manager access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return profile.company_memberships.filter(
            company_role__in=["owner", "manager"]
        ).exists()


class IsBusinessUser(BasePermission):
    message = "Business user access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return profile.company_memberships.filter(company_role="owner").exists()


class IsAdmin(BasePermission):
    message = "Administrator access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        profile = getattr(user, "profile", None)
        if not profile:
            return False
        return profile.company_memberships.filter(company_role="owner").exists()
