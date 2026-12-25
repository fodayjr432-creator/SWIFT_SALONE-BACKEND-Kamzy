from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.deliveries.api.views import DeliveryRequestViewSet

router = DefaultRouter()
router.register(r"delivery-requests", DeliveryRequestViewSet, basename="delivery-request")

urlpatterns = [
    path("", include(router.urls)),
]
