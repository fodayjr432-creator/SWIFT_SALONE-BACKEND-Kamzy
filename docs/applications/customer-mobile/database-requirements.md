# Customer Mobile Application — Database Requirements

## Owned/read tables

- `public.customer_profiles`
- `public.customer_addresses`
- `public.bookings`
- `public.booking_stops`
- `public.booking_assignments`
- `public.trips`
- `public.trip_status_history`
- `public.payments`
- `public.payment_methods`
- `public.payment_transactions`
- `public.refunds`
- `public.notifications`
- `public.audit_logs`
- `public.driver_location_updates (read-only)`

## Constraints and integrity

- Foreign keys and uniqueness are owned by the external Supabase/PostgreSQL schema (models are unmanaged).
- Customer/driver/org scoping must be enforced in queries and, where supported, RLS/grants.
- Booking/delivery/trip/payment transitions require explicit status guards and row locks.
- Audit rows are append-only by policy; no update/delete API.
- Location/high-volume tables need indexing/retention review.

## Migration safety

- Django models are unmanaged; do not run Django migrations against production.
- Schema changes require an external DDL/migration review, backup, and rollback plan.
- Verify live schema, constraints, indexes, privileges, and RLS before integration.
