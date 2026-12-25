# Data Flow

## Authentication flow

1. Client authenticates with Supabase Auth (outside Django).
2. Client sends `Authorization: Bearer <access_token>` to Django.
3. `SupabaseAuthentication` verifies JWT signature via Supabase JWKS, validates `iss`/`aud`/`exp`/`sub`.
4. `sub` (UUID) resolved to `public.users` via `UserProfile.auth_user_id`.
5. Suspended/closed accounts rejected.
6. Authenticated `SupabaseUser` (profile + token payload) attached to request.

## Booking creation flow (customer)

1. Customer calls `POST /api/v1/bookings/` with `BookingCreateSerializer` payload.
2. View resolves `customer` from authenticated `customer_profile` (read-only; not client-supplied).
3. Booking created with `status="requested"`, `currency="SLE"`, `booking_reference` UUID.
4. Optional `stops` created as `BookingStop` rows.
5. Response: `BookingSerializer` representation.

## Assignment flow (driver)

1. Dispatch creates `BookingAssignment` (status `offered`) linking booking, driver, vehicle.
2. Driver calls `POST /api/v1/drivers/driver/{id}/accept/` or `/reject/`.
3. Accept requires `status="offered"` and assignment assigned to driver; sets `status="accepted"`, `responded_at`.
4. Reject sets `status="declined"`, `responded_at`, `ended_at`. No automatic reassignment (awaiting business rules).

## Trip start flow (driver)

1. Driver calls `POST /api/v1/trips/{id}/start/`.
2. Validates: driver assigned to trip, `trip.status="not_started"`, booking `status` in `assigned`/`accepted`, accepted assignment exists for driver+booking.
3. Sets `trip.status="in_progress"`, `started_at`; activates assignment; creates `TripStatusHistory`.

## Trip completion flow (driver)

1. Driver calls `POST /api/v1/trips/{id}/complete/`.
2. Requires `trip.status="in_progress"`; sets `status="completed"`, `completed_at`; creates `TripStatusHistory`.

## Delivery flow (customer/business)

1. Customer creates `DeliveryRequest` linked to their booking (`DeliveryRequestCreateSerializer` validates booking ownership).
2. Status transitions: `requested` → `assigned` → `picked_up` → `in_transit` → `delivered`/`failed`/`cancelled`.
3. Modification blocked when `delivered`/`failed`/`cancelled`; cancel allowed only when `requested`.
4. `DeliveryProof` records evidence (`proof_type`, `storage_path`, `captured_by`, `captured_at`).

## Location update flow (driver)

1. Driver submits `DriverLocationUpdate` (latitude, longitude, optional accuracy/speed/heading).
2. Only the authenticated driver may update their own location (API layer not yet implemented; model exists).
3. No permanent write per GPS update recommended (retention policy pending).

## Notification flow

1. `Notification` rows created per user (model exists; API/background delivery not yet implemented).
2. Types: booking updates, assignment events, trip status changes, delivery status changes, payment updates, admin alerts.

## Payment flow (framework only)

1. `Payment` initiated with `idempotency_key`, `amount`, `currency`, `status="pending"`.
2. Provider callback verified server-side (not yet implemented; awaiting provider selection).
3. `PaymentTransaction` ledger entries; `Refund` lifecycle. No client-trusted success.
