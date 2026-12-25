from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    path("", include("apps.common.urls")),
    path("customers/", include("apps.customers.urls")),
    path("bookings/", include("apps.bookings.urls")),
    path("deliveries/", include("apps.deliveries.urls")),
    path("drivers/", include("apps.drivers.urls")),
    path("trips/", include("apps.trips.urls")),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
