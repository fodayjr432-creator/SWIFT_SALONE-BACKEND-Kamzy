# API Documentation — Swift Salone Backend

**Product:** Swift Salone (TINKAX BILTƐK)  
**Base path:** `/api/v1/`  
**Auth:** Supabase JWT Bearer (`Authorization: Bearer <access_token>`). `auth_user_id` (JWT `sub`) resolved to `public.users`.  
**OpenAPI:** `/api/v1/schema/` (drf-spectacular), `/api/v1/docs/` (Swagger UI).  
**Pagination:** PageNumberPagination, page size 25, except driver assignments which return a plain list by default and support opt-in pagination via `page`/`page_size`.
**Rate limiting:** Anon 60/min, User 120/min.
**Errors:** Structured `{"error": {"code": <status>, "message": ..., "details": ...}}`.

**Proprietary notice:** Copyright © 2026 TINKAX BILTƐK. All Rights Reserved. Swift Salone Backend is proprietary and confidential; this applies only to original TINKAX BILTƐK components. Third-party software remains under its own license. See `LICENSE`, `COPYRIGHT`, `NOTICE`, and `THIRD_PARTY_LICENSES.md`. Proposed for legal review.

> Note: sections 1-9 describe the pre-audit baseline and include historical "not implemented" statuses. Section 10 documents the post-audit additions and current endpoint status. Use `docs/integrations/integration-status.md` and the application references for the current matrix.

## Canonical routes and compatibility aliases

Canonical routes:

- `/api/v1/bookings/`
- `/api/v1/trips/`

Compatibility aliases retained for existing clients:

- `/api/v1/bookings/bookings/`
- `/api/v1/trips/trips/`

Both route sets use the same viewsets, permissions, serializers, and response contracts. The compatibility aliases are retained until a separate deprecation and migration decision is approved.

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
| `/api/v1/ready/` | GET | None | Any | — | readiness checks; `503` when database is unavailable | Implemented; mocked verification, live DB pending |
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
| `/api/v1/bookings/` | GET | Bearer | Customer | — | booking list (own); canonical route, compatibility alias `/api/v1/bookings/bookings/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/bookings/` | POST | Bearer | Customer | `BookingCreateSerializer` | booking; canonical route, compatibility alias `/api/v1/bookings/bookings/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/bookings/{id}/` | GET | Bearer | Customer | — | booking; canonical route, compatibility alias `/api/v1/bookings/bookings/{id}/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/bookings/{id}/cancel/` | POST | Bearer | Customer | — | cancelled booking; canonical route, compatibility alias `/api/v1/bookings/bookings/{id}/cancel/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Bearer | Customer | `DeliveryRequestCreateSerializer` | delivery request | Implemented but not fully tested |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | delivery request | Implemented but not fully tested |

Customer notes:
- Booking creation: customer resolved from authenticated profile; `customer`, `booking_reference`, `status`, fares, `currency` are read-only.
- Cancellation: blocked when `status` is `completed` or `cancelled`; cancellation uses a row lock and transaction.
- Booking PUT/PATCH/DELETE remain enabled on the booking viewset. This is a product-owner decision and was not changed in Phase 1.
- Delivery create validates that the referenced `booking` belongs to the authenticated customer.
- Delivery edits remain permitted in `assigned`, `picked_up`, and `in_transit`; this is a product-owner decision and was not changed in Phase 1.
- Customer registration/authentication integration (Supabase signup → profile creation) is **not implemented** in Django; Supabase Auth owns signup. Profile creation after signup is awaiting business-rule confirmation.
- Customer notifications, payment records, booking history (list covers history), journey information: partially covered; notification API not implemented.

## 2. Driver Mobile API

| Endpoint | Method | Auth | Role | Request body | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/drivers/driver/assignments/` | GET | Bearer | Driver | — | assignment list; plain list by default, opt-in `page`/`page_size` pagination | Implemented; unit/serializer tests pass, DB-backed execution pending |
| `/api/v1/drivers/driver/{id}/accept/` | POST | Bearer | Driver | — | assignment | Implemented; DB-gated workflow test prepared, execution pending |
| `/api/v1/drivers/driver/{id}/reject/` | POST | Bearer | Driver | — | assignment | Implemented; DB-gated workflow test prepared, execution pending |
| `/api/v1/trips/` | GET | Bearer | Driver/Customer | — | trip list; canonical route, compatibility alias `/api/v1/trips/trips/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/trips/{id}/` | GET | Bearer | Driver/Customer | — | trip; canonical route, compatibility alias `/api/v1/trips/trips/{id}/` | Implemented; route/serializer tests pass, DB-backed execution pending |
| `/api/v1/trips/{id}/start/` | POST | Bearer | Driver | — | trip; canonical route, compatibility alias `/api/v1/trips/trips/{id}/start/` | Implemented; DB-gated workflow tests prepared, execution pending |
| `/api/v1/trips/{id}/complete/` | POST | Bearer | Driver | — | trip; canonical route, compatibility alias `/api/v1/trips/trips/{id}/complete/` | Implemented; DB-gated workflow tests prepared, execution pending |

Driver notes:
- Assignment list returns a plain list by default. `page` and `page_size` opt in to paginated responses; page size defaults to 25 and is capped at 100.
- Accept/reject require `status == "offered"` and assignment assigned to the driver. Accept uses booking/assignment row locks and a transaction; reject locks the assignment.
- Reject sets status `declined` and `ended_at`. No automatic reassignment (awaiting business-rule confirmation).
- Trip responses include `status_history`.
- Trip start requires: driver assigned to trip, `trip.status == "not_started"`, booking `status` in `assigned`/`accepted`, an accepted assignment for driver+booking; it locks booking, trip, and assignment, activates the assignment, and records `TripStatusHistory` in one transaction.
- Trip complete requires `trip.status == "in_progress"`; locks booking and trip and records `TripStatusHistory` in one transaction.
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

---

## 10. Backend additions (post-audit implementation)

The sections above reflect the pre-audit state. The following endpoints were implemented and tested in this phase. They use the same authentication, permissions, pagination, error, and database conventions.

### Customer profile current-user route

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/customers/profile/me/` | GET/PUT/PATCH | Customer | Profile fields (`date_of_birth`, `profile_photo_path`, `preferred_language`) | Updated profile | Implemented and tested |

`/api/v1/customers/profile/` remains the profile collection/detail lookup for the authenticated customer; `PATCH` on the collection is not a valid update action. Use `/profile/me/` for the current profile.

### Driver profile and location

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/drivers/driver/profile/` | GET | Driver | — | Driver profile/availability | Implemented and tested |
| `/api/v1/drivers/driver/profile/` | PATCH | Driver | `availability_status` only | Updated profile + audit | Implemented and tested |
| `/api/v1/drivers/location/` | POST | Driver | latitude/longitude, optional accuracy/speed/heading | Location record | Implemented and tested |
| `/api/v1/drivers/location/` | GET | Driver | — | Own paginated location history | Implemented and tested |

Validation: latitude -90..90, longitude -180..180, non-negative accuracy/speed, heading 0..360. Location writes are scoped to the authenticated driver.

### Fleet management

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/fleet/me/` | GET | Fleet member | — | Memberships/roles | Implemented and tested |
| `/api/v1/fleet/companies/` | GET | Fleet member | — | Companies the caller belongs to | Implemented and tested |
| `/api/v1/fleet/companies/{id}/` | GET | Fleet member | — | Company detail | Implemented and tested |
| `/api/v1/fleet/companies/{id}/vehicles/` | GET | Fleet member | — | Company vehicles | Implemented and tested |
| `/api/v1/fleet/companies/{id}/vehicles/add/` | POST | Owner/manager | registration/vehicle type/make/model/status | Created vehicle | Implemented and tested |
| `/api/v1/fleet/vehicles/{id}/` | GET/PUT/PATCH | Company member/owner-manager | Vehicle fields | Updated vehicle + audit | Implemented and tested |
| `/api/v1/fleet/companies/{id}/drivers/` | GET | Fleet member | — | Drivers actively assigned to company vehicles | Implemented and tested |
| `/api/v1/fleet/companies/{id}/assignments/` | GET | Fleet member | — | Driver-vehicle assignments | Implemented and tested |
| `/api/v1/fleet/assignments/` | POST | Owner/manager of vehicle company | `driver`, `vehicle` | Created assignment + audit | Implemented and tested |
| `/api/v1/fleet/assignments/{id}/unassign/` | POST | Owner/manager | — | Closed assignment + audit | Implemented and tested |

Isolation: querysets are scoped to the caller's companies; writes require owner/manager. Cross-org access is 403/404. Duplicate active driver/vehicle assignments are rejected.

### Booking dispatch

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/bookings/{id}/assign/` | POST | Owner/manager of vehicle organization | `driver_id`, `vehicle_id` | Assignment ID + booking status | Implemented and tested |

Creates an `offered` assignment, sets booking `assigned`, blocks active/duplicate offers, writes audit, and notifies customer/driver. Driver accept is at `/api/v1/drivers/driver/{assignment_id}/accept/`; it now also updates bookings in `assigned` status and notifies the customer.

### Delivery workflow

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/deliveries/delivery-requests/{id}/assign/` | POST | Owner/manager | `driver_id`, `vehicle_id` | Assignment/delivery status | Implemented and tested |
| `/api/v1/deliveries/delivery-requests/{id}/pickup/` | POST | Assigned driver/ops | — | `picked_up`; booking `in_progress` | Implemented and tested |
| `/api/v1/deliveries/delivery-requests/{id}/in_transit/` | POST | Assigned driver/ops | — | `in_transit` | Implemented and tested |
| `/api/v1/deliveries/delivery-requests/{id}/delivered/` | POST | Assigned driver/ops | `proof_type`, `recipient_name`, optional `storage_path` | `delivered`; booking `completed`; proof | Implemented and tested |
| `/api/v1/deliveries/delivery-requests/{id}/cancel/` | POST | Customer (allowed status) or ops | — | `cancelled`; assignments/booking cancelled | Implemented (cancel edge tests pending) |

Customers receive 403 on pickup/in-transit/delivered. Delivery status is read-only in serializers; transitions use actions. Proof stores metadata; file upload/storage validation is not implemented.

### Payments

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/payments/` | GET | Customer | — | Own payment history (paginated) | Implemented and tested |
| `/api/v1/payment-methods/` | GET/POST/PATCH/DELETE | Customer | Payment method fields | Own methods | Implemented; CRUD edge tests pending |
| `/api/v1/payments/cash/` | POST | Assigned driver/ops of completed booking | `booking_id`, `idempotency_key`, optional amount/provider reference | Verified payment + charge transaction | Implemented and tested |
| `/api/v1/payments/refunds/` | POST | Customer or ops | `payment_id`, `amount`, `reason` | Requested refund | Implemented and tested (request/over-refund) |

Cash settlement requires a completed booking and an accepted/active/completed assignment; duplicate settlement/keys are rejected; idempotent retries return the existing payment. Refunds are `requested` and are not auto-approved. Online providers/callbacks are not implemented.

### Notifications

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/notifications/` | GET | Any authenticated user | optional `unread=true` | Own notifications | Implemented and tested |
| `/api/v1/notifications/{id}/mark_read/` | POST | Notification owner | — | Updated notification | Implemented and tested |
| `/api/v1/notifications/mark-all-read/` | POST | Any authenticated user | — | Marked-read count | Implemented and tested |
| `/api/v1/notifications/unread_count/` | GET | Any authenticated user | — | Unread count | Implemented and tested |
| `/api/v1/notifications/templates/` | GET | Any authenticated user | — | Static template catalog | Implemented; dynamic templates pending |

Event notifications are created for booking created/assigned/accepted/cancelled, assignment offered, trip started/completed, payment verified, and delivery picked up/delivered. External channels/templates/retry/admin creation are not implemented.

### Trip cancellation

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/trips/{id}/cancel/` | POST | Assigned driver or booking customer | — | `cancelled`; booking/assignment cancelled; audit/notification | Implemented and tested |

Only `not_started` trips can be cancelled; completed/in-progress/other states are rejected.
