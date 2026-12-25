# Business Customer & Delivery Portal — Overview

**Platform:** Web  
**Primary responsibility:** Business accounts, delivery requests, delivery tracking, and business transactions.

## Status: Partially Ready

Delivery request create/list/retrieve/update/cancel is implemented and scoped to the customer's bookings. Business organisation/account management, delivery evidence creation, business transaction records, and business reporting are not implemented.

## Implemented backend capabilities

- Delivery request create/list/retrieve/update/cancel (`/api/v1/deliveries/delivery-requests/`), scoped to the customer's bookings.
- Delivery status transitions: `requested` → `assigned` → `picked_up` → `in_transit` → `delivered`/`failed`/`cancelled`.
- `DeliveryProof` model and serializer exist (proof listing nested in delivery response); proof creation endpoint not implemented.

## Not implemented

- Business organisation management
- Business customer accounts (distinct from `TransportCompany`/`CompanyUser`)
- Delivery evidence file upload
- Business transaction records
- Business reporting

## Authentication & permissions

- Supabase Bearer JWT required.
- `IsSupabaseAuthenticated` + `IsActiveAccount` + `IsCustomer` on delivery endpoints.
- Querysets scoped to the authenticated customer's bookings.

## Data ownership

- `delivery_requests` (via booking customer FK) belong to the authenticated customer/business account.

## Dependencies

- Depends on `bookings`, `deliveries`, `accounts`, `customers`.

## Tests

`tests/test_serializers.py` — delivery serializer field mapping, removed-field rejection, create-serializer ownership validation.  
No database-backed delivery tests (no test DB credentials).
