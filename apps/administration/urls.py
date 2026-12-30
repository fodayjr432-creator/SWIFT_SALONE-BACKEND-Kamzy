from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api.views import AdminDashboardAPIView, PlatformStaffViewSet
from .api.finance import FinanceSummaryView, RefundViewSet

router = DefaultRouter()
router.register("staff", PlatformStaffViewSet, basename="platform-staff")
router.register("refunds", RefundViewSet, basename="refund")

urlpatterns = [
    path("dashboard/", AdminDashboardAPIView.as_view(), name="admin-dashboard"),
    path("finance/summary/", FinanceSummaryView.as_view(), name="finance-summary"),
    path("", include(router.urls)),
]
