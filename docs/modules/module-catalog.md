# Module Catalog

Each `apps/*` directory is a business-domain module. This catalog documents what every important module does so a new developer can understand the repository without reading all of it.

## apps/common — Shared infra

- **Purpose:** Authentication, permissions, exception handling, health checks.
- **Business responsibility:** Cross-cutting request handling shared by all five applications.
- **Main files:** `authentication.py`, `permissions.py`, `exception_handler.py`, `views.py`, `urls.py`.
- **Models:** None.
- **API endpoints:** `GET /api/v1/health/`, `GET /api/v1/auth-status/`.
- **Services:** None (authentication class is the service boundary).
- **Auth/permissions:** `SupabaseAuthentication`; `IsSupabaseAuthenticated`, `IsActiveAccount`, `IsCustomer`, `IsDriver`, `IsCompanyMember`, `IsFleetManager`, `IsBusinessUser`, `IsAdmin`.
- **Dependencies:** `apps.accounts` (UserProfile).
- **Consumed by:** All five applications.
- **Tests:** `tests/test_authentication.py`, `tests/test_permissions.py`.
- **Known limitations:** `business_user`/`admin` roles not present in schema; JWT not verified against live Supabase.
- **Extend safely:** Add permission classes here; do not change `SupabaseAuthentication` without re-testing all authenticated endpoints.

## apps/accounts — Identity

- **Purpose:** Application profiles linked to Supabase `auth.users`.
- **Business responsibility:** Resolve authenticated `auth_user_id` (`sub`) to `public.users`.
- **Main files:** `models.py` (`UserProfile`).
- **Models/tables:** `UserProfile` → `public.users` (unmanaged).
- **API endpoints:** None (model only).
- **Auth/permissions:** Consumed by `SupabaseAuthentication` and all permission classes.
- **Dependencies:** None.
- **Consumed by:** All modules (via `user`/`assigned_by`/`captured_by`/`actor_user` FKs).
- **Tests:** `tests/test_permissions.py` (reverse accessor check).
- **Known limitations:** Live table unverified (no DB credentials).
- **Extend safely:** Do not change `db_table` without confirming live table name.

## apps/customers — Customer domain

- **Purpose:** Customer profiles and address book.
- **Business responsibility:** Customer account data and delivery destination management.
- **Main files:** `models.py`, `api/views.py`, `serializers/profile.py`, `urls.py`.
- **Models/tables:** `CustomerProfile` → `public.customer_profiles`; `CustomerAddress` → `public.customer_addresses` (unmanaged).
- **API endpoints:** `GET/PUT/PATCH /api/v1/customers/profile/`, `GET/POST /api/v1/customers/addresses/`, item variants.
- **Auth/permissions:** `IsSupabaseAuthenticated`, `IsActiveAccount`, `IsCustomer`; queryset scoped to customer profile.
- **Dependencies:** `apps.accounts`.
- **Consumed by:** Customer Mobile; Business/Delivery (address-related indirectly).
- **Tests:** None dedicated.
- **Known limitations:** Not DB-tested.
- **Extend safely:** Keep `customer` FK read-only on create to enforce ownership.

## apps/drivers — Driver domain

- **Purpose:** Driver assignment dashboard.
- **Business responsibility:** Drivers view and respond to assignments.
- **Main files:** `models.py`, `api/views.py`, `urls.py`.
- **Models/tables:** `DriverProfile` → `public.driver_profiles` (unmanaged).
- **API endpoints:** `GET /api/v1/drivers/driver/assignments/`, `POST .../accept/`, `POST .../reject/`.
- **Auth/permissions:** `IsDriver`; queryset scoped to driver.
- **Dependencies:** `apps.bookings` (BookingAssignment).
- **Consumed by:** Driver Mobile.
- **Tests:** `tests/test_permissions.py` (`IsDriver`).
- **Known limitations:** Profile/availability/location/earnings not implemented; not DB-tested.
- **Extend safely:** Assignment status transitions are shared with `bookings`; coordinate changes.

## apps/vehicles — Fleet assets

- **Purpose:** Vehicle registry and driver-vehicle assignment history.
- **Business responsibility:** Track vehicles owned by organisations and assigned to drivers.
- **Main files:** `models.py` (`Vehicle`, `DriverVehicleAssignment`).
- **Models/tables:** `public.vehicles`, `public.driver_vehicle_assignments` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** None (model only; to be added with fleet API).
- **Dependencies:** `apps.organizations`, `apps.drivers`, `apps.accounts`.
- **Consumed by:** Fleet Management (not implemented), trips (vehicle FK).
- **Tests:** None.
- **Known limitations:** No API layer.
- **Extend safely:** Do not remove shared fields used by trips.

## apps/organizations — Organisations

- **Purpose:** Transport companies, company membership, roles.
- **Business responsibility:** Multi-tenancy via organisations and `company_role`.
- **Main files:** `models.py` (`TransportCompany`, `CompanyUser`).
- **Models/tables:** `public.transport_companies`, `public.company_users` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** `IsCompanyMember`, `IsFleetManager`, `IsBusinessUser`, `IsAdmin` use `company_role`.
- **Dependencies:** `apps.accounts`.
- **Consumed by:** Fleet, admin (not implemented), role checks across modules.
- **Tests:** `tests/test_permissions.py`.
- **Known limitations:** `business_user`/`admin` roles not in choices; awaiting confirmation.
- **Extend safely:** Role changes affect all permission classes; update integration matrix.

## apps/bookings — Booking domain

- **Purpose:** Booking lifecycle, stops, assignments.
- **Business responsibility:** Create and manage bookings; shared by customer, driver, admin, fleet.
- **Main files:** `models.py`, `api/views.py`, `serializers/booking.py`, `urls.py`.
- **Models/tables:** `Booking` → `public.bookings`; `BookingStop` → `public.booking_stops`; `BookingAssignment` → `public.booking_assignments` (unmanaged).
- **API endpoints:** `GET/POST /api/v1/bookings/`, `GET /api/v1/bookings/{id}/`, `POST .../cancel/`.
- **Auth/permissions:** `IsSupabaseAuthenticated`, `IsActiveAccount`; customer-scoped queryset.
- **Dependencies:** `apps.customers`, `apps.accounts`.
- **Consumed by:** Customer, Driver (assignments), Trips, Deliveries, Payments, Admin/Fleet (planned).
- **Tests:** `tests/test_serializers.py`.
- **Known limitations:** Assignment reassignment workflow not implemented; not DB-tested.
- **Extend safely:** Shared booking logic — do not duplicate for another app; coordinate status changes with trips/deliveries.

## apps/trips — Journey management

- **Purpose:** Trip execution and status history.
- **Business responsibility:** Drivers start/complete trips linked to bookings.
- **Main files:** `models.py`, `api/views.py`, `urls.py`.
- **Models/tables:** `Trip` → `public.trips`; `TripStatusHistory` → `public.trip_status_history` (unmanaged).
- **API endpoints:** `GET /api/v1/trips/`, `GET /api/v1/trips/{id}/`, `POST .../start/`, `POST .../complete/`.
- **Auth/permissions:** Driver-scoped or customer-of-booking; `start`/`complete` require `IsDriver`.
- **Dependencies:** `apps.bookings`, `apps.drivers`, `apps.vehicles`, `apps.accounts`.
- **Consumed by:** Driver Mobile; Customer (view), Admin/Fleet (planned).
- **Tests:** None dedicated.
- **Known limitations:** `start` bug fixed (undefined `profile`); not DB-tested.
- **Extend safely:** Status transitions shared with bookings; coordinate.

## apps/deliveries — Delivery domain

- **Purpose:** Delivery requests, items, proof.
- **Business responsibility:** Delivery lifecycle scoped to customer bookings.
- **Main files:** `models.py`, `api/views.py`, `serializers/delivery.py`, `serializers/delivery_create.py`, `urls.py`.
- **Models/tables:** `DeliveryRequest` → `public.delivery_requests`; `DeliveryItem` → `public.delivery_items`; `DeliveryProof` → `public.delivery_proof` (unmanaged).
- **API endpoints:** `GET/POST /api/v1/deliveries/delivery-requests/`, item variants.
- **Auth/permissions:** `IsCustomer`; booking-ownership validation on create.
- **Dependencies:** `apps.bookings`, `apps.accounts`.
- **Consumed by:** Customer Mobile, Business/Delivery.
- **Tests:** `tests/test_serializers.py` (field mapping, removed-field rejection, ownership validation).
- **Known limitations:** Serializer field mismatches fixed; proof creation endpoint missing; not DB-tested.
- **Extend safely:** Shared delivery logic; do not duplicate for business app.

## apps/payments — Financial

- **Purpose:** Payment methods, payments, transactions, refunds.
- **Business responsibility:** Financial ledger (framework only; no provider integrated).
- **Main files:** `models.py` (`PaymentMethod`, `Payment`, `PaymentTransaction`, `Refund`).
- **Models/tables:** `public.payment_methods`, `public.payments`, `public.payment_transactions`, `public.refunds` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** None (model only).
- **Dependencies:** `apps.bookings`, `apps.accounts`.
- **Consumed by:** Customer, Driver (planned), Business (planned), Admin (planned).
- **Tests:** None.
- **Known limitations:** No API, no callback verification, no provider; awaiting provider selection and financial rules.
- **Extend safely:** Do not hardcode commission/refund rates; await product confirmation.

## apps/notifications — Notifications

- **Purpose:** User notifications.
- **Business responsibility:** Store notification records (delivery mechanism not implemented).
- **Main files:** `models.py` (`Notification`).
- **Models/tables:** `public.notifications` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** None.
- **Dependencies:** `apps.accounts`.
- **Consumed by:** All five (planned).
- **Tests:** None.
- **Known limitations:** No API, no background delivery, no retry/dedup.
- **Extend safe:** Add Celery/Redis task queue before enabling.

## apps/location_tracking — Location

- **Purpose:** Driver location updates.
- **Business responsibility:** Store driver GPS updates (retention policy pending).
- **Main files:** `models.py` (`DriverLocationUpdate`).
- **Models/tables:** `public.driver_location_updates` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** None.
- **Dependencies:** `apps.drivers`.
- **Consumed by:** Driver Mobile, Admin/Fleet (planned).
- **Tests:** None.
- **Known limitations:** No API; no per-GPS-write avoidance; no retention.
- **Extend safely:** Avoid permanent write per GPS update; consider PostGIS.

## apps/audit — Audit log

- **Purpose:** Operational audit trail.
- **Business responsibility:** Immutable record of actor/actions/entities.
- **Main files:** `models.py` (`AuditLog`).
- **Models/tables:** `public.audit_logs` (unmanaged).
- **API endpoints:** None.
- **Auth/permissions:** None.
- **Dependencies:** `apps.accounts`.
- **Consumed by:** Admin (planned).
- **Tests:** None.
- **Known limitations:** No API, no automatic audit-event emission.
- **Extend safely:** Emit audit events in services for status-changing operations.
