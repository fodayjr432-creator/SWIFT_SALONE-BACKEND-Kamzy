from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.drivers.api.views import DriverDashboardViewSet

router = DefaultRouter()
router.register(r"driver", DriverDashboardViewSet, basename="driver")

urlpatterns = [
    path("", include(router.urls)),
]
