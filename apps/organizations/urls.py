from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.organizations.api.views import (
    DriverVehicleAssignmentViewSet,
    FleetAccountView,
    FleetCompanyViewSet,
    VehicleViewSet,
)

router = DefaultRouter()
router.register(r"companies", FleetCompanyViewSet, basename="fleet-company")
router.register(r"vehicles", VehicleViewSet, basename="fleet-vehicle")
router.register(r"assignments", DriverVehicleAssignmentViewSet, basename="fleet-assignment")

urlpatterns = [
    path("", include(router.urls)),
    path("me/", FleetAccountView.as_view(), name="fleet-me"),
]