# Modular Architecture

## Module catalogue

Each `apps/*` directory is a business-domain module. All domain models are `managed = False`; the schema is owned by Supabase/PostgreSQL.

| Module | Responsibility | Key files | API mounted |
|---|---|---|---|
| `apps/common` | Authentication, permissions, exception handling, health | `authentication.py`, `permissions.py`, `exception_handler.py`, `views.py`, `urls.py` | `/api/v1/` (health, auth-status) |
| `apps/accounts` | Identity profiles linked to Supabase `auth.users` | `models.py` (`UserProfile`) | None (model only) |
| `apps/customers` | Customer profiles and address book | `models.py`, `api/views.py`, `serializers/profile.py`, `urls.py` | `/api/v1/customers/` |
| `apps/drivers` | Driver profiles and assignment dashboard | `models.py`, `api/views.py`, `urls.py` | `/api/v1/drivers/` |
| `apps/vehicles` | Vehicles and driver-vehicle assignments | `models.py` (`Vehicle`, `DriverVehicleAssignment`) | None (model only) |
| `apps/organizations` | Transport companies, membership, roles | `models.py` (`TransportCompany`, `CompanyUser`) | None (model only) |
| `apps/bookings` | Booking lifecycle, stops, assignments | `models.py`, `api/views.py`, `serializers/booking.py`, `urls.py` | `/api/v1/bookings/` |
| `apps/trips` | Trip execution, status history, start/complete | `models.py`, `api/views.py`, `urls.py` | `/api/v1/trips/` |
| `apps/deliveries` | Delivery requests, items, proof | `models.py`, `api/views.py`, `serializers/delivery.py`, `serializers/delivery_create.py`, `urls.py` | `/api/v1/deliveries/` |
| `apps/payments` | Payment methods, payments, transactions, refunds | `models.py` | None (model only) |
| `apps/notifications` | User notifications | `models.py` (`Notification`) | None (model only) |
| `apps/location_tracking` | Driver location updates | `models.py` (`DriverLocationUpdate`) | None (model only) |
| `apps/audit` | Audit log | `models.py` (`AuditLog`) | None (model only) |

## Separation of concerns

- **Models:** database representation and essential behaviour (unmanaged; no schema ownership).
- **Serializers:** input validation and API representation; explicit fields only (mass-assignment protection).
- **Views:** HTTP handling, queryset scoping by ownership/organisation, action endpoints.
- **Permissions:** authorization (authentication + role/organisation/ownership).
- **Authentication:** `SupabaseAuthentication` verifies Supabase JWT and resolves `public.users`.
- **Services:** business logic should live in service functions, not bloated view methods (guideline; partial).
- **Tasks:** background processing (not yet configured — Celery/Redis decision pending).
- **Tests:** automated verification under `tests/`.

## Shared vs application-specific

Shared modules (reusable across applications): `common`, `bookings`, `trips`, `payments`, `organizations`, `vehicles`, `deliveries`, `notifications`, `location_tracking`, `audit`, `accounts`.

Application-facing API layers expose only authorized operations:
- Customer: bookings, deliveries, own profile/addresses.
- Driver: assignments, own trips.
- Business/delivery: delivery-requests scoped to customer bookings.
- Admin/dispatch: not yet implemented.
- Fleet: not yet implemented.

No duplicate booking, trip, or payment business logic exists per application; all five use the shared domain modules through their respective authorized APIs.
