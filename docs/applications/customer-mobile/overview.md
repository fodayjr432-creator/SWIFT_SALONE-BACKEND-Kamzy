# Customer Mobile Application — Overview

**Platform:** Mobile  
**Primary responsibility:** Customer registration, bookings, journeys, payments, and account management.

## Scope

The customer application allows a customer to create and manage bookings, view journey information, maintain a profile and address book, create delivery requests, and view payment records.

## Implemented backend capabilities

- Customer profile retrieve/update (`/api/v1/customers/profile/`)
- Customer address book CRUD (`/api/v1/customers/addresses/`)
- Booking list (own bookings only) and booking creation (`/api/v1/bookings/`)
- Booking retrieve and cancellation (`/api/v1/bookings/{id}/cancel/`)
- Delivery request create/list/retrieve/update/cancel, scoped to the customer's bookings (`/api/v1/deliveries/delivery-requests/`)

## Not yet implemented

- Customer registration / profile creation after Supabase signup (Supabase Auth owns signup; Django profile creation pending product confirmation)
- Customer notifications
- Customer payment history / transaction records
- Journey information detail beyond booking/trip

## Authentication & permissions

- Supabase Bearer JWT required.
- `IsSupabaseAuthenticated` + `IsActiveAccount` on all endpoints.
- `IsCustomer` for customer-specific write operations.
- Querysets scoped to the authenticated customer profile; no cross-customer access.

## Data ownership

- `customer_profiles`, `customer_addresses`, `bookings` (customer FK), `delivery_requests` (via booking) belong to the authenticated customer.

## Tests

`tests/test_serializers.py` — booking create validation, read-only fields.  
`tests/test_permissions.py` — `IsCustomer`, `IsActiveAccount`, `IsSupabaseAuthenticated`.  
`tests/test_authentication.py` — JWT header handling.  
No database-backed customer tests (no test DB credentials).
