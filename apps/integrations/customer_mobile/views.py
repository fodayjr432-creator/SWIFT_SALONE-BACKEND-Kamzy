"""Customer Mobile Integration Façade — Swift Salone Backend.

This façade shapes the customer-mobile contract surface (/api/v1/integrations/customer/...)
and delegates all business logic to the apps.customers domain layer. No state machine,
validation rule, or side effect is reimplemented here.

Endpoints:
- GET/PATCH /api/v1/integrations/customer/profile/me/
- GET/POST   /api/v1/integrations/customer/addresses/

Auth: Supabase JWT bearer + active customer account.
"""
from apps.customers.api.views import CustomerAddressViewSet, CustomerProfileViewSet


customer_profile_me = CustomerProfileViewSet.as_view({
    "get": "me",
    "put": "me",
    "patch": "me",
})

customer_addresses = CustomerAddressViewSet.as_view({
    "get": "list",
    "post": "create",
})

__all__ = ["customer_profile_me", "customer_addresses"]
