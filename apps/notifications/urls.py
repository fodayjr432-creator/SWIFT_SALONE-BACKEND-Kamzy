from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.notifications.api.views import NotificationTemplateView, NotificationViewSet

router = DefaultRouter()
router.register(r"", NotificationViewSet, basename="notification")

urlpatterns = [
    path("", include(router.urls)),
    path("templates/", NotificationTemplateView.as_view(), name="notification-templates"),
]