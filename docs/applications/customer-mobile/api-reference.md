# Customer Mobile Application — API Reference

**Base path:** `/api/v1/`  
**Auth:** Supabase Bearer JWT (`Authorization: Bearer <access_token>`)

## Endpoints

| Endpoint | Method | Auth | Role | Request | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/customers/profile/` | GET | Bearer | Customer | — | `CustomerProfileSerializer` | Implemented, not DB-tested |
| `/api/v1/customers/profile/{id}/` | GET/PUT/PATCH | Bearer | Customer | profile fields | profile | Implemented, not DB-tested |
| `/api/v1/customers/addresses/` | GET/POST | Bearer | Customer | address fields | address list | Implemented, not DB-tested |
| `/api/v1/customers/addresses/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | address | Implemented, not DB-tested |
| `/api/v1/bookings/` | GET | Bearer | Customer | — | booking list (own) | Implemented, not DB-tested |
| `/api/v1/bookings/` | POST | Bearer | Customer | `BookingCreateSerializer` | booking | Implemented, not DB-tested |
| `/api/v1/bookings/{id}/` | GET | Bearer | Customer | — | booking | Implemented, not DB-tested |
| `/api/v1/bookings/{id}/cancel/` | POST | Bearer | Customer | — | cancelled booking | Implemented, not DB-tested |
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Bearer | Customer | `DeliveryRequestCreateSerializer` | delivery request | Implemented, not DB-tested |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | delivery request | Implemented, not DB-tested |

## Notes

- Booking creation: `customer`, `booking_reference`, `status`, fares, `currency` are read-only.
- Cancellation: blocked when `status` is `completed` or `cancelled`.
- Delivery create validates that the referenced booking belongs to the authenticated customer.
- No customer registration, notification, or payment-history endpoints.
