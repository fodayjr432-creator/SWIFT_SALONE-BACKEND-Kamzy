# Entity Relationships

## Identity

- `auth.users` (Supabase Auth) 1:1 `public.users.auth_user_id`
- `public.users` 1:1 `public.customer_profiles` (via `user` FK)
- `public.users` 1:1 `public.driver_profiles` (via `user` FK)

## Organisations & fleet

- `public.transport_companies` 1:N `public.vehicles` (via `company` FK)
- `public.users` N:M `public.transport_companies` via `public.company_users` (`company` + `user` FKs)
- `public.driver_profiles` N:M `public.vehicles` via `public.driver_vehicle_assignments`

## Bookings & trips

- `public.customer_profiles` 1:N `public.bookings` (via `customer` FK)
- `public.bookings` 1:N `public.booking_stops` (via `booking` FK)
- `public.bookings` 1:N `public.booking_assignments` (via `booking` FK)
- `public.bookings` 1:1 `public.trips` (via `booking` FK)
- `public.trips` 1:N `public.trip_status_history` (via `trip` FK)

## Deliveries

- `public.bookings` 1:1 `public.delivery_requests` (via `booking` FK)
- `public.delivery_requests` 1:N `public.delivery_items` (via `delivery_request` FK)
- `public.delivery_requests` 1:N `public.delivery_proof` (via `delivery_request` FK)

## Payments

- `public.bookings` 1:N `public.payments` (via `booking` FK)
- `public.users` 1:N `public.payments` (via `user` FK)
- `public.payments` 1:N `public.payment_transactions` (via `payment` FK)
- `public.payments` 1:N `public.refunds` (via `payment` FK)

## Supporting

- `public.users` 1:N `public.notifications` (via `user` FK)
- `public.users` 1:N `public.driver_location_updates` (via `driver` FK... actually via `driver` FK to driver_profiles)
- `public.users` 1:N `public.audit_logs` (as `actor_user`)

## Verification status

All relationships are model-level (Django `ForeignKey`/`OneToOneField`). Live DB foreign-key constraints, `ON DELETE` behaviour, and index names are unverified (no credentials).
