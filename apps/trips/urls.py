from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.trips.api.views import TripViewSet

router = SimpleRouter()
router.register(r"", TripViewSet, basename="trip")

urlpatterns = [
    path("", include(router.urls)),
]
