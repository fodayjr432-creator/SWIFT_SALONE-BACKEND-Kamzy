# Database mapping

## Source of truth

This repo treats the supplied Supabase schema as the design baseline and explicitly avoids assuming readiness for a live database. The mapping below reflects the checked SQL specification, not a claim about an existing environment.

## Domain mapping

- `public.users` -> application identity and access linking
- `public.customer_profiles` -> customer domain profile
- `public.customer_addresses` -> customer address book
- `public.driver_profiles` -> driver verification and profiles
- `public.transport_companies` -> fleet/company organizations
- `public.company_users` -> membership of a user in a company
- `public.vehicles` -> fleet asset registry
- `public.driver_vehicle_assignments` -> driver-to-vehicle assignment history
- `public.bookings` -> request, booking and price lifecycle
- `public.booking_stops` -> multi-stop routing data
- `public.booking_assignments` -> assignment and acceptance workflow
- `public.trips` -> operational trip execution
- `public.trip_status_history` -> trip change log
- `public.delivery_requests` -> delivery-specific request payloads
- `public.delivery_items` -> bundled item information
- `public.delivery_proof` -> evidence of delivery completion
- `public.payment_methods` -> user payment methods
- `public.payments` -> payment ledger entries
- `public.payment_transactions` -> payment event ledger
- `public.refunds` -> refund lifecycle records
- `public.driver_location_updates` -> GPS updates
- `public.notifications` -> user notifications
- `public.audit_logs` -> internal operational audit trail

## Django ownership strategy

The project is structured around domain apps, but the schema is still owned by PostgreSQL/Supabase. Any future schema changes should be versioned and reviewed as production-impacting operations, not treated as a casual local migration step.

## Implementation guidance

The backend should read and write using authenticated API logic and validated service-side business rules. The database remains the integrity boundary, while Django handles transport/auth validation and orchestration.
