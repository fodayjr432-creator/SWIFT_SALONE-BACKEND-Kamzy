from django.urls import path

from apps.integrations.customer_mobile.views import customer_addresses, customer_profile_me

urlpatterns = [
    path("profile/me/", customer_profile_me, name="integration-customer-profile-me"),
    path("addresses/", customer_addresses, name="integration-customer-addresses"),
]
