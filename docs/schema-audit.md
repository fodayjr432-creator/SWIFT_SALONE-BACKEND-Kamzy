# Schema audit

## Scope

This audit is based on the supplied Supabase SQL starter schema `swift_salone_schema_v3_supabase.sql` and the explicit requirement not to assume it matches a live database without verification.

## Summary

The schema is a focused starter design for a new Supabase project. It centers on `public.users` as the application profile linked to `auth.users`, and then defines separate customer, driver, company, vehicle, booking, trip, delivery, payment, notification and audit tables.

## Core table inventory

### Identity and user profiles

- `public.users`
  - `id` BIGINT identity PK
  - `auth_user_id` UUID unique FK to `auth.users(id)` with `ON DELETE CASCADE`
  - `public_id` UUID unique, default `gen_random_uuid()`
  - `email`, `phone`, `full_name`, `account_status`
  - `email_verified_at`, `phone_verified_at`
  - `created_at`, `updated_at`
  - `CHECK (email IS NOT NULL OR phone IS NOT NULL)`
  - Unique lower-case email index and phone index for non-null values

- `public.customer_profiles`
  - linked 1:1 to `public.users`
  - stores customer preferences and DOB

- `public.customer_addresses`
  - one-to-many customer addresses
  - ensures at most one `is_default = true` per customer via partial unique index

### Drivers, companies and fleet

- `public.driver_profiles`
  - linked 1:1 to `public.users`
  - driver verification and availability states
  - rating constraints and joined timestamp

- `public.transport_companies`
  - organization records with verification status

- `public.company_users`
  - joins users to companies, role-constrained

- `public.vehicles`
  - company-owned vehicles with status lifecycle

- `public.driver_vehicle_assignments`
  - active assignment uniqueness enforced by partial unique indexes

### Booking and trip workflow

- `public.bookings`
  - booking identity and address info
  - status lifecycle and fare constraints
  - coordinates checked in pairs
- `public.booking_stops`
  - ordered route stops for a booking
- `public.booking_assignments`
  - assignment states and current assignment uniqueness
- `public.trips`
  - trip records linked to booking, driver and vehicle
- `public.trip_status_history`
  - immutable-ish status audit trail for trips

### Delivery records

- `public.delivery_requests`
  - package and recipient metadata for a booking
- `public.delivery_items`
  - per-item payloads
- `public.delivery_proof`
  - proof artifacts for delivery completion

### Payments

- `public.payment_methods`
  - user payment instruments
- `public.payments`
  - booking-level payment records with idempotency and audit semantics
- `public.payment_transactions`
  - ledger-like transaction entries with JSON details
- `public.refunds`
  - refund request and status tracking

### Supporting records

- `public.driver_location_updates`
  - GPS updates with status and timestamps
- `public.notifications`
  - per-user notifications; direct client update policy is intentionally limited
- `public.audit_logs`
  - no client-facing access policy by default

## Foreign keys and relationships

The schema expresses explicit foreign key integrity across the main domains. Key patterns include:

- user-to-profile relationships using `user_id`
- customer-to-booking relationships
- booking-to-assignment-to-driver/vehicle relationships
- trip-to-booking 1:1 relationship
- payment-to-booking and payment-to-user relationships
- delivery-request-to-booking relationship

## Constraints and validation

Notable constraints include:

- status enums on user account, driver verification, assignment, trip and payment stages
- coordinate pair validation for address lat/lon pairs
- fare and amount checks to prevent negative values
- active assignment uniqueness by driver and vehicle
- partial unique indexes for default address and active assignment state
- `CHECK ((status = 'verified') = (verified_at IS NOT NULL) OR status IN ('refunded','partially_refunded'))` on `public.payments`

## Security observations

- RLS is enabled on all core tables.
- `auth.uid()` is used to resolve the current authenticated user.
- `SECURITY DEFINER` helper functions are used to avoid recursive RLS evaluation.
- `anon` access is revoked at the end of the schema.
- Authenticated access is deliberately limited and should be validated with actual test cases.

## Unresolved questions

- The live database was not inspected because the workspace does not contain a connected Supabase instance or read-only schema inspection output.
- Payment-provider integration and trusted server-side enforcement are not implemented in this repo and require verified provider docs before production claims.
- RLS contains a starting point but requires real integration testing with role-specific accounts before launch.

## Audit conclusion

The schema is suitable as a design baseline for a new greenfield Supabase project, but it is not a safe drop-in migration for an existing database. The implementation should treat it as a verified specification for new work and should compare against live schema output before any production deployment.
