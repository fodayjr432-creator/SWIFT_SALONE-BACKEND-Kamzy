# API Documentation — Swift Salone Backend

**Product:** Swift Salone (TINKAX BILTƐK)  
**Base path:** `/api/v1/`  
**Auth:** Supabase JWT Bearer (`Authorization: Bearer <access_token>`). `auth_user_id` (JWT `sub`) resolved to `public.users`.  
**OpenAPI:** `/api/v1/schema/` (drf-spectacular), `/api/v1/docs/` (Swagger UI).  
**Pagination:** PageNumberPagination, page size 25.  
**Rate limiting:** Anon 60/min, User 120/min.  
**Errors:** Structured `{"error": {"code": <status>, "message": ..., "details": ...}}`.

Status key:
- **Implemented and tested:** endpoint exists, behavior verified by automated test.
- **Implemented but not fully tested:** endpoint exists; no database-backed test (no live DB credentials).
- **Partially implemented:** model/serializer exist; endpoint limited.
- **Not implemented:** no endpoint.
- **Awaiting business-rule confirmation:** behavior depends on unconfirmed product rules.
- **Awaiting external integration:** requires provider (payment, SMS, push).

## Shared endpoints

| Endpoint | Method | Auth | Role | Request | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/health/` | GET | None | Any | — | `{status, service}` | Implemented and tested |
| `/api/v1/auth-status/` | GET | None | Any | — | auth scheme description | Implemented and tested |
| `/api/v1/schema/` | GET | None | Any | — | OpenAPI schema | Implemented |
| `/api/v1/docs/` | GET | None | Any | — | Swagger UI | Implemented |

## 1. Customer Mobile API

| Endpoint | Method | Auth | Role | Request body | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/customers/profile/` | GET/PUT/PATCH | Bearer | Customer | profile fields | `CustomerProfileSerializer` | Implemented but not fully tested (no live DB) |
| `/api/v1/customers/profile/{id}/` | GET/PUT/PATCH | Bearer | Customer | — | profile | Implemented but not fully tested |
| `/api/v1/customers/addresses/` | GET/POST | Bearer | Customer | address fields | address list | Implemented but not fully tested |
| `/api/v1/customers/addresses/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | address | Implemented but not fully tested |
| `/api/v1/bookings/` | GET | Bearer | Customer | — | booking list (own) | Implemented but not fully tested |
| `/api/v1/bookings/` | POST | Bearer | Customer | `BookingCreateSerializer` | booking | Implemented but not fully tested |
| `/api/v1/bookings/{id}/` | GET | Bearer | Customer | — | booking | Implemented but not fully tested |
| `/api/v1/bookings/{id}/cancel/` | POST | Bearer | Customer | — | cancelled booking | Implemented but not fully tested |
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Bearer | Customer | `DeliveryRequestCreateSerializer` | delivery request | Implemented but not fully tested |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | delivery request | Implemented but not fully tested |

Customer notes:
- Booking creation: customer resolved from authenticated profile; `customer`, `booking_reference`, `status`, fares, `currency` are read-only.
- Cancellation: blocked when `status` is `completed` or `cancelled`.
- Delivery create validates that the referenced `booking` belongs to the authenticated customer.
- Customer registration/authentication integration (Supabase signup → profile creation) is **not implemented** in Django; Supabase Auth owns signup. Profile creation after signup is awaiting business-rule confirmation.
- Customer notifications, payment records, booking history (list covers history), journey information: partially covered; notification API not implemented.

## 2. Driver Mobile API

| Endpoint | Method | Auth | Role | Request body | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/drivers/driver/assignments/` | GET | Bearer | Driver | — | assignment list | Implemented but not fully tested |
| `/api/v1/drivers/driver/{id}/accept/` | POST | Bearer | Driver | — | assignment | Implemented but not fully tested |
| `/api/v1/drivers/driver/{id}/reject/` | POST | Bearer | Driver | — | assignment | Implemented but not fully tested |
| `/api/v1/trips/` | GET | Bearer | Driver/Customer | — | trip list | Implemented but not fully tested |
| `/api/v1/trips/{id}/` | GET | Bearer | Driver/Customer | — | trip | Implemented but not fully tested |
| `/api/v1/trips/{id}/start/` | POST | Bearer | Driver | — | trip | Implemented but not fully tested |
| `/api/v1/trips/{id}/complete/` | POST | Bearer | Driver | — | trip | Implemented but not fully tested |

Driver notes:
- Accept/reject require `status == "offered"` and assignment assigned to the driver.
- Reject sets status `declined` and `ended_at`. No automatic reassignment (awaiting business-rule confirmation).
- Trip start requires: driver assigned to trip, `trip.status == "not_started"`, booking `status` in `assigned`/`accepted`, an accepted assignment for driver+booking; activates assignment and records `TripStatusHistory`.
- Trip complete requires `trip.status == "in_progress"`; records `TripStatusHistory`.
- Driver profile, verification status, availability, location updates, earnings: **not implemented** (no API layer; `DriverProfile` model exists).
- Earnings/payment records: awaiting financial-rule confirmation.

## 3. Administration and Dispatch API

No dedicated administration/dispatch viewset or URLs exist. `apps.dispatch` was removed from `INSTALLED_APPS` because no dispatch module exists.

| Area | Status |
|---|---|
| Administrative access / user management | Not implemented |
| Driver and vehicle verification | Not implemented |
| Booking oversight | Partially (customer-scoped booking list only) |
| Dispatch management | Not implemented |
| Assignment oversight | Partially (driver-scoped only) |
| Trip monitoring | Partially (read-only trips) |
| Platform operational reports | Not implemented |
| Administrative permissions | Not implemented |
| Audit history | `AuditLog` model exists; no API |

**Status: Not ready.** Requires product confirmation of admin role model (schema lacks `admin`/`dispatcher` enforcement) before implementation.

## 4. Fleet Management API

No fleet API layer exists. `TransportCompany`, `Vehicle`, `CompanyUser`, `DriverVehicleAssignment` models exist but have no views, serializers, or URLs.

| Area | Status |
|---|---|
| Fleet organisation management | Not implemented |
| Fleet staff and membership | Not implemented |
| Vehicle registration and management | Not implemented |
| Driver management | Not implemented |
| Vehicle/driver assignment | Not implemented |
| Fleet activity / reports | Not implemented |
| Organisation-level permissions | `IsCompanyMember`, `IsFleetManager` exist; no endpoints |

**Status: Not ready.** Requires product confirmation of fleet role model.

## 5. Business Customer and Delivery API

| Endpoint | Method | Auth | Role | Request | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Bearer | Customer | `DeliveryRequestCreateSerializer` | delivery request | Implemented but not fully tested |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | delivery request | Implemented but not fully tested |

Business notes:
- Business organisation management, business customer accounts, business transaction records, business reporting: **not implemented**. No business profile/organisation model distinct from `TransportCompany`/`CompanyUser`.
- Delivery evidence (`DeliveryProof`) model and serializer exist; proof listing included nested in delivery response; proof creation endpoint not implemented.
- Delivery status updates: partial_update allowed unless `delivered`/`failed`/`cancelled`; cancel allowed only when `requested`.

## 6. Payment and Financial API

`PaymentMethod`, `Payment`, `PaymentTransaction`, `Refund` models exist but have **no views, serializers, or URLs**.

| Area | Status |
|---|---|
| Payment initiation | Not implemented |
| Payment confirmation | Not implemented |
| Failed/pending payments | Model states exist; no API |
| Provider callback verification | Not implemented |
| Transaction references / idempotency | `idempotency_key` field exists; no logic |
| Refund processing | Not implemented |
| Financial history / reconciliation / commission | Not implemented |

**Status: Not ready.** Awaiting payment provider selection (Orange Money/Afrmoney/other) and confirmed commission/refund/settlement rules. No provider credentials or callbacks configured.

## 7. Realtime and notifications

`Notification` model exists; `DriverLocationUpdate` model exists. No views/URLs for either. No WebSocket, no push, no background task processor (Celery/Redis) configured.

**Status: Not implemented.**

## 8. Endpoint inventory by application

| Application | Implemented endpoints | Not implemented |
|---|---|---|
| Customer | profile, addresses, bookings (create/list/cancel), delivery-requests (create/list/update/cancel) | registration, notifications, payment history |
| Driver | assignments, accept, reject, trips (list/retrieve/start/complete) | profile, availability, location, earnings |
| Admin/Dispatch | none | all |
| Fleet | none | all |
| Business/Delivery | delivery-requests (scoped to customer bookings) | business org, accounts, evidence creation, reporting |

## 9. Conventions

- All request/response bodies are JSON.
- Dates/times are ISO-8601 UTC.
- Money fields are `SLE` currency by default, 2 decimal places.
- Coordinates are decimal degrees, 7 places.
- `booking_reference` and `payment_reference` are UUIDs.
- Versioned under `/api/v1/`; future breaking changes via `/api/v2/`.
