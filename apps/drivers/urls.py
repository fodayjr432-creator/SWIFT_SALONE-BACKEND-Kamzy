from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.drivers.api.views import DriverDashboardViewSet, DriverLocationViewSet

router = DefaultRouter()
router.register(r"driver", DriverDashboardViewSet, basename="driver")
router.register(r"location", DriverLocationViewSet, basename="driver-location")

urlpatterns = [
    path("", include(router.urls)),
]
