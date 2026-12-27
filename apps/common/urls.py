from django.urls import path

from .views import auth_status, healthcheck, readiness

urlpatterns = [
    path("health/", healthcheck, name="healthcheck"),
    path("ready/", readiness, name="ready"),
    path("auth/", auth_status, name="auth-status"),
]
