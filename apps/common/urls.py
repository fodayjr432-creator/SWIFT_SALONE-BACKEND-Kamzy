from django.urls import path

from .views import auth_status, healthcheck

urlpatterns = [
    path("health/", healthcheck, name="healthcheck"),
    path("auth/", auth_status, name="auth-status"),
]
