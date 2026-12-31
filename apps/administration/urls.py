from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api.views import AdminDashboardAPIView, DashboardOverviewView, PlatformStaffViewSet, AuditActivityView
from .api.finance import FinanceSummaryView, RefundViewSet
from .api.setup import SetupStatusView, InitialAdministratorView, IdentityMeView

router = DefaultRouter()
router.register("staff", PlatformStaffViewSet, basename="platform-staff")
router.register("refunds", RefundViewSet, basename="refund")

urlpatterns = [
    path("setup/status/", SetupStatusView.as_view(), name="setup-status"),
    path("setup/initial-administrator/", InitialAdministratorView.as_view(), name="initial-administrator"),
    path("identity/me/", IdentityMeView.as_view(), name="identity-me"),
    path("dashboard/", AdminDashboardAPIView.as_view(), name="admin-dashboard"),
    path("dashboard/overview/", DashboardOverviewView.as_view(), name="admin-dashboard-overview"),
    path("audit/activity/", AuditActivityView.as_view(), name="audit-activity"),
    path("finance/summary/", FinanceSummaryView.as_view(), name="finance-summary"),
    path("", include(router.urls)),
]
