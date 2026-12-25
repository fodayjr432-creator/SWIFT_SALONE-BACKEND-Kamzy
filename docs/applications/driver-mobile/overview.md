# Driver Mobile Application — Overview

**Platform:** Mobile  
**Primary responsibility:** Driver registration, verification, availability, assignments, trips, and earnings.

## Scope

The driver application allows a driver to view and respond to assignments, manage the trip lifecycle, and view earnings/payment records.

## Implemented backend capabilities

- Driver assignment list (`/api/v1/drivers/driver/assignments/`)
- Assignment accept (`POST .../accept/`) and reject (`POST .../reject/`)
- Trip list/retrieve (driver-scoped) (`/api/v1/trips/`)
- Trip start (`POST /api/v1/trips/{id}/start/`) and complete (`POST /api/v1/trips/{id}/complete/`)

## Not yet implemented

- Driver profile, verification status, availability
- Driver location updates
- Driver earnings and payment records (awaiting financial-rule confirmation)
- Driver registration

## Authentication & permissions

- Supabase Bearer JWT required.
- `IsSupabaseAuthenticated` + `IsActiveAccount` + `IsDriver` on driver endpoints.
- Assignments scoped to the authenticated driver; trips scoped to driver or customer-of-booking.

## Data ownership

- `driver_profiles`, assignments (driver FK), trips (driver FK) belong to the authenticated driver.

## Tests

`tests/test_permissions.py` — `IsDriver`.  
`tests/test_serializers.py` — booking read-only fields.  
No database-backed driver tests (no test DB credentials).
