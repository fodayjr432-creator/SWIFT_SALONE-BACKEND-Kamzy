# Customer Mobile Application — API Reference

**Base path:** `/api/v1/`  
**Auth:** Supabase Bearer JWT (`Authorization: Bearer <access_token>`)  
**Errors:** structured `{"error":{"code":...,"message":...,"details":...}}`

Canonical routes: `/api/v1/bookings/` and `/api/v1/trips/`, with retained compatibility aliases `/api/v1/bookings/bookings/` and `/api/v1/trips/trips/`. Aliases use the same viewsets/contracts.

## Endpoints

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/customers/profile/me/` | GET/PUT/PATCH | Customer | Profile fields (`date_of_birth`, `profile_photo_path`, `preferred_language`) | Profile | Implemented and tested |
| `/api/v1/customers/profile/` | GET/PUT/PATCH | Customer | Profile fields (current profile; collection action is not the canonical update route) | Profile | Implemented; update canonical is `/profile/me/` |
| `/api/v1/customers/profile/{id}/` | GET/PUT/PATCH | Customer | — | Current profile (legacy detail; server resolves the authenticated profile) | Implemented |
| `/api/v1/customers/addresses/` | GET/POST | Customer | Address fields | Address list | Implemented but not DB-tested |
| `/api/v1/customers/addresses/{id}/` | GET/PUT/PATCH/DELETE | Customer | — | Address | Implemented but not DB-tested |
| `/api/v1/bookings/` | GET | Customer | — | Own booking list | Implemented and tested |
| `/api/v1/bookings/` | POST | Customer | `BookingCreateSerializer` (stops included) | Created booking + audit/notification | Implemented and tested |
| `/api/v1/bookings/{id}/` | GET | Customer | — | Booking | Implemented and tested |
| `/api/v1/bookings/{id}/cancel/` | POST | Customer | — | Cancelled booking; assignments/audit/notification | Implemented and tested |
| `/api/v1/bookings/{id}/assign/` | POST | Fleet owner/manager (not customer) | `driver_id`, `vehicle_id` | Assignment + booking status | Implemented and tested (fleet role) |
| `/api/v1/trips/` | GET | Customer/Driver | — | Trip list (scoped) | Implemented and tested |
| `/api/v1/trips/{id}/` | GET | Customer/Driver | — | Trip + status history | Implemented and tested |
| `/api/v1/trips/{id}/cancel/` | POST | Customer (before start) or assigned driver | — | Cancelled trip/booking/assignment + audit/notification | Implemented and tested |
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Customer | `DeliveryRequestCreateSerializer` | Delivery request | Implemented and tested (via workflow) |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Customer | — | Delivery request | Implemented; cancel via DELETE for `requested` |
| `/api/v1/deliveries/delivery-requests/{id}/assign/` | POST | Fleet owner/manager | `driver_id`, `vehicle_id` | Assignment/delivery status | Implemented and tested (fleet role) |
| `/api/v1/payments/` | GET | Customer | — | Own payment history (paginated) | Implemented and tested |
| `/api/v1/payment-methods/` | GET/POST/PATCH/DELETE | Customer | Payment method fields | Own methods | Implemented; CRUD edge tests pending |
| `/api/v1/payments/cash/` | POST | Assigned driver/ops (not customer) | `booking_id`, `idempotency_key`, optional amount | Verified payment | Implemented and tested (driver/ops) |
| `/api/v1/payments/refunds/` | POST | Customer/ops | `payment_id`, `amount`, `reason` | Requested refund | Implemented and tested (request/over-refund) |
| `/api/v1/notifications/` | GET | Customer | optional `unread=true` | Own notifications | Implemented and tested |
| `/api/v1/notifications/{id}/mark_read/` | POST | Customer | — | Updated notification | Implemented and tested |
| `/api/v1/notifications/mark-all-read/` | POST | Customer | — | Marked-read count | Implemented and tested |
| `/api/v1/notifications/unread_count/` | GET | Customer | — | Unread count | Implemented and tested |
| `/api/v1/notifications/templates/` | GET | Customer | — | Static template catalog | Implemented; dynamic templates pending |

## Notes

- Booking creation: `customer`, `booking_reference`, `status`, fares, and `currency` are read-only; stops are created in the same transaction with audit/notification.
- Booking cancellation is blocked for completed/cancelled and in-progress states; allowed states are requested/quoted/assigned/accepted. It cancels offered/accepted assignments and writes audit/notification.
- Booking update/delete remain available on the viewset (product-owner decision); status/fare/identity remain read-only.
- Delivery edits remain permitted in assigned/picked_up/in_transit; delivery status is read-only and transitions use actions. Customers cannot pickup or mark delivered (403).
- Cash settlement is performed by the assigned driver or fleet owner/manager after completion; customers cannot self-settle (403).
- Refunds start as `requested`; approval/settlement is not automatic.
- Notifications are user-scoped. External channels, dynamic templates, retry, and admin creation are not implemented.
- Customer registration/profile provisioning after Supabase signup is not implemented; awaiting the Supabase/product flow.