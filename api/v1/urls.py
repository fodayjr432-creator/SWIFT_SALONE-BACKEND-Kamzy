from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    path("", include("apps.common.urls")),
    path("customers/", include("apps.customers.urls")),
    path("integrations/customer/", include("apps.integrations.customer_mobile.urls")),
    path("bookings/bookings/", include("apps.bookings.urls")),
    path("bookings/", include("apps.bookings.urls")),
    path("deliveries/", include("apps.deliveries.urls")),
    path("payments/", include("apps.payments.urls")),
    path("drivers/", include("apps.drivers.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("fleet/", include("apps.organizations.urls")),
    path("trips/trips/", include("apps.trips.urls")),
    path("trips/", include("apps.trips.urls")),
    path("admin/", include("apps.administration.urls")),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
