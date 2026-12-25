# Database Schema and Model Mapping

**Product:** Swift Salone (TINKAX BILTƐK)  
**Database platform:** PostgreSQL / Supabase (intended)  
**Django ownership:** All models `managed = False`; schema owned externally by Supabase/PostgreSQL. Django performs no `CREATE/ALTER/DROP` via migrations.

## 1. Ownership strategy

- No Django migration files exist for these models.
- `makemigrations` must NOT be run against a live database without explicit review and approval.
- The Supabase schema (`swift_salone_schema_v3_supabase.sql`) is the design baseline; the live database was NOT inspected (no credentials available).
- All `db_table` values corrected to standard schema-qualified form `public.<table>`.

## 2. Model-to-table mapping

| Django model | App | Database table | Managed | Key fields |
|---|---|---|---|---|
| `UserProfile` | accounts | `public.users` | No | `auth_user_id` UUID unique, `public_id`, `email`, `phone`, `full_name`, `account_status`, `email_verified_at`, `phone_verified_at`, `created_at`, `updated_at` |
| `UserProfileProxy` | accounts | (abstract) | No | — |
| `TransportCompany` | organizations | `public.transport_companies` | No | `company_name`, `registration_number` unique, `phone`, `email`, `address`, `verification_status`, `created_at` |
| `CompanyUser` | organizations | `public.company_users` | No | `company` FK -> transport_companies, `user` FK -> users, `company_role` (owner/manager/dispatcher/staff), `created_at` |
| `CustomerProfile` | customers | `public.customer_profiles` | No | `user` 1:1 -> users, `date_of_birth`, `profile_photo_path`, `preferred_language`, `created_at`, `updated_at` |
| `CustomerAddress` | customers | `public.customer_addresses` | No | `customer` FK, `label`, `address_text`, `latitude`, `longitude`, `is_default`, `created_at` |
| `DriverProfile` | drivers | `public.driver_profiles` | No | `user` 1:1 -> users, `driver_code` unique, `verification_status`, `availability_status`, `rating`, `joined_at`, `verified_at` |
| `Vehicle` | vehicles | `public.vehicles` | No | `company` FK -> transport_companies, `registration_number` unique, `vehicle_type`, `make`, `model`, `manufacture_year`, `passenger_capacity`, `status`, `created_at` |
| `DriverVehicleAssignment` | vehicles | `public.driver_vehicle_assignments` | No | `driver` FK -> driver_profiles, `vehicle` FK -> vehicles, `assigned_at`, `unassigned_at`, `assigned_by` FK -> users |
| `Booking` | bookings | `public.bookings` | No | `booking_reference` UUID unique, `customer` FK -> customer_profiles, `service_type`, `pickup_address`, `pickup_latitude/longitude`, `destination_address`, `destination_latitude/longitude`, `scheduled_for`, `status`, `estimated_fare`, `final_fare`, `currency`, `notes`, `created_at`, `updated_at` |
| `BookingStop` | bookings | `public.booking_stops` | No | `booking` FK -> bookings, `stop_order`, `address_text`, `latitude`, `longitude`, `instructions` |
| `BookingAssignment` | bookings | `public.booking_assignments` | No | `booking` FK -> bookings, `driver` FK -> driver_profiles, `vehicle` FK -> vehicles, `status` (offered/accepted/declined/active/completed/cancelled), `assigned_at`, `responded_at`, `ended_at`, `assigned_by` FK -> users |
| `Trip` | trips | `public.trips` | No | `booking` 1:1 -> bookings, `driver` FK -> driver_profiles, `vehicle` FK -> vehicles, `status` (not_started/in_progress/completed/cancelled/incident), `started_at`, `completed_at`, `start_odometer`, `end_odometer`, `created_at` |
| `TripStatusHistory` | trips | `public.trip_status_history` | No | `trip` FK -> trips, `old_status`, `new_status`, `changed_by` FK -> users, `notes`, `changed_at` |
| `DeliveryRequest` | deliveries | `public.delivery_requests` | No | `booking` 1:1 -> bookings, `sender_name`, `sender_phone`, `recipient_name`, `recipient_phone`, `parcel_description`, `parcel_value`, `delivery_fee`, `status`, `created_at` |
| `DeliveryItem` | deliveries | `public.delivery_items` | No | `delivery_request` FK, `item_name`, `quantity`, `weight_kg`, `notes` |
| `DeliveryProof` | deliveries | `public.delivery_proof` | No | `delivery_request` FK, `proof_type`, `storage_path`, `recipient_name`, `captured_by` FK -> users, `captured_at` |
| `PaymentMethod` | payments | `public.payment_methods` | No | `user` FK -> users, `method_type`, `provider_name`, `provider_reference`, `is_default`, `status`, `created_at` |
| `Payment` | payments | `public.payments` | No | `payment_reference` UUID unique, `booking` FK -> bookings, `user` FK -> users, `payment_method` FK, `amount`, `currency`, `status`, `idempotency_key` unique, `provider_reference`, `verified_at`, `created_at` |
| `PaymentTransaction` | payments | `public.payment_transactions` | No | `payment` FK -> payments, `transaction_type`, `amount`, `provider_transaction_reference` unique, `status`, `details` JSON, `occurred_at` |
| `Refund` | payments | `public.refunds` | No | `payment` FK -> payments, `amount`, `reason`, `status`, `processed_at`, `created_at` |
| `Notification` | notifications | `public.notifications` | No | `user` FK -> users, `type`, `title`, `message`, `status`, `read_at`, `created_at` |
| `DriverLocationUpdate` | location_tracking | `public.driver_location_updates` | No | `driver` FK -> driver_profiles, `latitude`, `longitude`, `accuracy_meters`, `speed_kmh`, `heading_degrees`, `captured_at` |
| `AuditLog` | audit | `public.audit_logs` | No | `actor_user` FK -> users, `action`, `entity_type`, `entity_id`, `before_data` JSON, `after_data` JSON, `created_at` |

## 3. Key relationships

- Identity: `auth.users` (Supabase Auth) 1:1 `public.users.auth_user_id`.
- `public.users` 1:1 `public.customer_profiles` and `public.driver_profiles`.
- `public.users` N:M `public.transport_companies` via `public.company_users`.
- `public.transport_companies` 1:N `public.vehicles`.
- `public.driver_profiles` N:M `public.vehicles` via `public.driver_vehicle_assignments`.
- `public.customer_profiles` 1:N `public.bookings`.
- `public.bookings` 1:N `public.booking_stops`.
- `public.bookings` 1:N `public.booking_assignments`.
- `public.bookings` 1:1 `public.trips`.
- `public.bookings` 1:1 `public.delivery_requests`.
- `public.delivery_requests` 1:N `public.delivery_items` and `public.delivery_proof`.
- `public.bookings` 1:N `public.payments`.
- `public.payments` 1:N `public.payment_transactions` and `public.refunds`.
- `public.users` 1:N `public.notifications`, `public.driver_location_updates`, `public.audit_logs` (as actor).

## 4. Unverified items

The following could not be confirmed against a live database (no credentials):
- Actual column names/types in the live `public.*` tables.
- Primary key column names (Django assumes `id`).
- Foreign-key constraint names and `ON DELETE` behavior.
- Indexes, unique constraints, partial indexes, CHECK constraints.
- Row-level security policies, grants, and `auth.uid()` usage.
- Whether `auth_user_id` in `public.users` matches the Supabase JWT `sub` claim format (UUID).

## 5. Required verification (before production)

1. Obtain read-only access to the Supabase project and diff `public.*` catalog against this mapping.
2. Confirm `db_table` values produce resolvable tables.
3. Confirm RLS policies enforce customer/driver/company data isolation.
4. Confirm indexes exist on foreign-key and lookup columns (`booking_id`, `driver_id`, `user_id`, `company_id`, `status`).
