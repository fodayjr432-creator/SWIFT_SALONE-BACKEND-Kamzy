# Internal Service Contracts — Swift Salone

**Current topology:** modular monolith; internal calls are in-process Python service functions/class methods. This document defines the contracts that future extracted services must preserve. No internal network/gRPC service exists today.

## Common rules

- Auth: internal calls inherit the authenticated Django user/context; future services must use mTLS or narrow internal JWTs, never end-user service-role credentials.
- Errors: structured `{error:{code,message,details}}`; 400 validation, 401 auth, 403 permission, 404 not found, 409/conflict where applicable, 429 rate limit, 500 internal.
- Timeouts/retries: define per call; use idempotency keys for mutations; exponential backoff with jitter; dead-letter after retries.
- Versioning: internal contracts versioned independently; additive changes preferred; breaking changes require compatibility analysis.
- Health: each service exposes liveness/readiness; readiness includes dependencies it cannot operate without.
- Data: one owner per table; direct cross-owner writes prohibited; use API/events/outbox.
- Idempotency: payment settlement uses an idempotency key; state transitions use status guards/row locks.

## 1. Driver profile/availability

- Endpoint: `GET/PATCH /api/v1/drivers/driver/profile/`
- Auth: driver JWT; active account.
- Request PATCH: `{availability_status}` only (`offline|available|busy|on_break`).
- Response: driver profile fields.
- Errors: 403 not driver; 404 profile missing; 400 invalid choice; 500 internal.
- Side effects: audit `driver.availability_changed`; no notification.
- Idempotency: PATCH is idempotent by target state.

## 2. Driver location

- Endpoint: `POST /api/v1/drivers/location/`
- Auth: driver JWT.
- Request: `latitude`, `longitude`, optional `accuracy_meters`, `speed_kmh`, `heading_degrees`.
- Validation: lat -90..90, lon -180..180, accuracy/speed >= 0, heading 0..360.
- Response: created location record with `captured_at`.
- Side effects: append location row; no audit per high-volume update (by design).
- Idempotency: not applicable; latest location wins by `captured_at`.
- Future realtime: event `driver.location.updated` with driver/user/geo/captured_at; consumers must be idempotent and tolerant of out-of-order timestamps.

## 3. Fleet company/vehicle/assignment

- Endpoints: `/api/v1/fleet/me/`, `/api/v1/fleet/companies/`, `/api/v1/fleet/companies/{id}/`, `/vehicles/`, `/vehicles/add/`, `/vehicles/{id}/`, `/drivers/`, `/assignments/`.
- Auth: fleet member; owner/manager for writes.
- Request/response: DRF serializers; IDs/fields as documented in `docs/integrations/api-reference.md`.
- Errors: 403 for non-member/non-manager; 404 for cross-org/not found; 400 for duplicate active assignment/validation.
- Side effects: vehicle creation/update audit; assignment creation audit; unassign sets `unassigned_at` and audits.
- Idempotency: client should use natural keys/retries safely; duplicate assignment returns 400.

## 4. Booking assignment and driver accept/reject

- `POST /api/v1/bookings/{id}/assign/` (fleet owner/manager): `{driver_id, vehicle_id}` → offered assignment, booking `assigned`.
- `POST /api/v1/drivers/driver/{assignment_id}/accept/` and `/reject/` (driver):
  - Accept only `offered`; sets assignment `accepted`, booking `accepted` if requested/quoted/assigned, audit, customer notification.
  - Reject only `offered`; sets `declined`, `responded_at`, `ended_at`.
- Errors: 403 not manager/driver; 404 assignment/booking; 400 invalid status/duplicate/active assignment; 409-style conflict surfaced as 400 with message.
- Concurrency: row locks; concurrent accept one 200/one 400.
- Idempotency: repeated accept returns 400 (not idempotent success); clients must handle terminal states.
- Events: `booking.assigned`, `booking.accepted`, `assignment.offered`, `assignment.declined`.

## 5. Delivery workflow

- `POST /api/v1/deliveries/delivery-requests/{id}/assign/` (fleet owner/manager): `{driver_id, vehicle_id}` → offered assignment, delivery/booking `assigned`.
- `pickup/` → `picked_up`, booking `in_progress`.
- `in_transit/` → `in_transit`.
- `delivered/` with `{proof_type, recipient_name, storage_path?}` → proof, delivery `delivered`, booking `completed`.
- `cancel/` → `cancelled`, assignments/booking cancelled where allowed.
- Auth: fleet manager for assign; assigned driver or fleet ops for pickup/in-transit/delivered; customer cancellation per rules.
- Errors: 403 customer attempting progress/complete; 400 invalid transition; 404; 500.
- Side effects: proof created with `captured_by` user; audit; customer notifications.
- Idempotency: repeated transitions return 400; delivery completion should be guarded by current status.
- Events: `delivery.assigned`, `delivery.picked_up`, `delivery.in_transit`, `delivery.delivered`, `delivery.cancelled`.

## 6. Cash settlement

- `POST /api/v1/payments/cash/`
- Auth: driver assigned to booking or fleet owner/manager of the vehicle's organization.
- Request: `booking_id`, `idempotency_key` (required), optional `amount`, `provider_reference`.
- Rules: booking completed; assignment accepted/active/completed; amount defaults to final/estimated fare; > 0; duplicate settlement/key rejected; idempotent retry returns existing payment for same booking/user.
- Response: payment object (verified) + charge transaction.
- Side effects: payment/transaction rows, audit, customer notification.
- Errors: 400 not completed/no amount/duplicate; 403 not authorized; 404 booking; 409/400 duplicate key/booking payment.
- Idempotency: required key; same key + different booking/user → 400.

## 7. Refund request

- `POST /api/v1/payments/refunds/`
- Auth: payment owner or fleet ops of the booking's vehicle organization.
- Request: `payment_id`, `amount`, `reason`.
- Rules: payment exists; amount > 0 and ≤ remaining (excluding rejected/failed refunds); refund `requested`; audit.
- Response: refund ID/status/amount.
- Errors: 400 over-remaining/invalid; 403; 404.
- No auto-approval/provider refund.

## 8. Notifications

- `GET /api/v1/notifications/` (owner), `?unread=true`, `GET /unread_count/`, `POST /{id}/mark_read/`, `POST /mark-all-read/`, `GET /templates/`.
- Auth: any authenticated active user; object scope is the caller's profile.
- Event creation: internal calls from booking/trip/payment/delivery flows; recipient is the business user's profile; failures logged, non-blocking.
- Event payloads (future): event name, recipient user/profile, type/title/message, occurred_at, idempotency/dedupe key.
- External channel contracts: provider-specific, signed/verified callbacks, delivery status, retry/dead-letter; not implemented.

## 9. Health/readiness

- `GET /api/v1/health/` → liveness.
- `GET /api/v1/ready/` → readiness with DB check; 503 and generic message on failure; no DB details leaked.

## 10. Contract governance

- Update this document when an internal contract changes.
- Add OpenAPI entries for external endpoints and tests for unauthorized/cross-tenant/invalid-transition cases.
- Extracted C++/Rust services must add a versioned interface, validation, errors, timeouts, retries, idempotency, health, tests, and benchmark evidence before adoption.