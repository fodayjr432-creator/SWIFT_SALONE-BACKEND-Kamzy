from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.trips.api.views import TripViewSet

router = DefaultRouter()
router.register(r"trips", TripViewSet, basename="trip")

urlpatterns = [
    path("", include(router.urls)),
]
