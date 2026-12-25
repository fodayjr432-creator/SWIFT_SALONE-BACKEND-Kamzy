# Backend Engineering Audit Report

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Audited branch:** current working branch (no git available in workspace; filesystem state audited)  
**Django version:** 5.2.19  
**Python version:** 3.11  

## 1. Scope

A full filesystem audit of the Django REST Framework backend was performed covering: project configuration, installed apps, dependencies, models, serializers, API views/viewsets, URL configuration, authentication, permissions, middleware, exception handling, database mapping, tests, environment handling, and existing documentation.

No live database connection or credentials were available, so runtime database behavior and Supabase RLS could not be executed. All model-to-table mappings are documented as unverified against a live schema.

## 2. Existing functionality

- Django 5.2 project under `config/` with `base.py`, `development.py`, `production.py` settings.
- `DATABASE_URL`-driven PostgreSQL-only database configuration (no SQLite).
- Supabase JWT bearer authentication (`apps/common/authentication.py`) validating signature, issuer, audience, expiry, `sub`, and resolving `public.users` via `auth_user_id`.
- Centralised exception handler (`apps/common/exception_handler.py`) returning structured `{"error": {...}}` responses.
- REST Framework defaults: JWT authentication, `IsSupabaseAuthenticated` + `IsActiveAccount` permissions, page-number pagination (25), throttling (anon 60/min, user 120/min), drf-spectacular OpenAPI schema.
- CORS restricted to configured origins.
- Domain apps with unmanaged models mapped to a Supabase schema:
  `accounts` (UserProfile), `organizations` (TransportCompany, CompanyUser), `customers`
  (CustomerProfile, CustomerAddress), `drivers` (DriverProfile), `vehicles` (Vehicle,
  DriverVehicleAssignment), `bookings` (Booking, BookingStop, BookingAssignment),
  `trips` (Trip, TripStatusHistory), `deliveries` (DeliveryRequest, DeliveryItem,
  DeliveryProof), `payments` (PaymentMethod, Payment, PaymentTransaction, Refund),
  `notifications` (Notification), `location_tracking` (DriverLocationUpdate),
  `audit` (AuditLog).
- Implemented API routes under `/api/v1/`: customers (profile, addresses), bookings
  (viewset with create/cancel), drivers (dashboard assignments/accept/reject), trips
  (read-only list/retrieve + start/complete), common (health, auth-status).
- drf-spectacular schema at `/api/v1/schema/`, Swagger UI at `/api/v1/docs/`.
- Existing test suite (before repair) consisted of placeholder `assertTrue(True)` tests.

## 3. Confirmed issues (with file, impact, resolution)

### Critical — application-breaking

| # | File | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 1 | `config/settings/base.py:60` | `apps.dispatch` listed in `INSTALLED_APPS` but no `apps/dispatch` module exists. | Django fails to load the app registry; the project cannot start. | Removed `apps.dispatch` from `INSTALLED_APPS`. No dispatch functionality exists in the repository. |
| 2 | All `apps/*/models.py` | `db_table` values used embedded double quotes, e.g. `'"public"."users"'`. Django splits `db_table` on `.` and quotes each segment, producing invalid SQL such as `FROM "\"public\".\"users\""`. | Every query against every unmanaged model would fail with a database programming error. | Changed all `db_table` values to standard schema-qualified form, e.g. `public.users`. Models remain unmanaged (no schema changes). |
| 3 | `apps/trips/api/views.py:35` | `start` action referenced `profile` without defining it (`changed_by=profile`). | Trip start raised `NameError`; drivers could not start trips. | Defined `profile` and `driver_profile`; added driver-trip authorization, booking-status precondition, accepted-assignment precondition, assignment activation, and audit history. |
| 4 | `apps/deliveries/serializers/delivery.py` | Serializers referenced fields that do not exist on the models: `DeliveryItem` (`description`, `declared_value`, `currency`), `DeliveryProof` (`file_path`, `submitted_by`, `submitted_at`), `DeliveryRequest` (`recipient_address`, `recipient_latitude`, `recipient_longitude`, `instructions`, `delivered_at`). | Serializer/endpoint would fail with `KeyError`/`FieldDoesNotExist`; delivery API unusable. | Corrected all serializer fields to match the actual model fields (`item_name`, `storage_path`, `captured_by`, `captured_at`, etc.). |

### Critical — authorization

| # | File | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 5 | `apps/common/permissions.py` | `IsFleetManager`, `IsBusinessUser`, `IsAdmin` filtered on a non-existent `role` field and invalid role values (`fleet_manager`, `business_user`, `admin`). `CompanyUser.company_role` defines `owner`, `manager`, `dispatcher`, `staff`. | Role-based access silently denied all users (broken) or allowed impersonation if `role` existed elsewhere. | Changed all references to `company_role` with valid choice values. Documented that `business_user` and `admin` roles are not present in the schema and require product confirmation. |

### High — missing API surface

| # | Area | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 6 | `apps/deliveries/` | Models and serializers existed but no views, URLs, or URL registration. `api/v1/urls.py` did not mount `deliveries`. | Delivery creation/tracking API unavailable to customer/business/driver apps. | Added `DeliveryRequestViewSet` (create/list/retrieve/update/cancel with customer-ownership scoping), `DeliveryRequestCreateSerializer`, `apps/deliveries/urls.py`, mounted at `/api/v1/deliveries/`. |

### High — tests

| # | File | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 7 | `tests/*.py` | All tests were empty `assertTrue(True)` placeholders; `conftest.py` forced a database fixture on every test. | No real verification; suite could not run without a live PostgreSQL test database. | Rewrote tests as meaningful assertions (serializer validation, field mapping, permission logic, JWT header handling). Simplified `conftest.py` so database access is opt-in. Suite runs without a live DB (33 passed). |

### Medium — configuration / secrets

| # | File | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 8 | Repository root | No `.env.example`; `README.md` references `.env.example` that did not exist. `base.py` fails hard if `DATABASE_URL`/`SECRET_KEY` missing. | Developers cannot run locally; risk of secrets being committed or guessed. | Added `.env.example` with placeholder-only values and documentation. `.env` already excluded by `.gitignore`. |

### Medium — model consistency

| # | File | Problem | Impact | Resolution |
|---|------|---------|--------|------------|
| 9 | `apps/bookings/models.py` | `BookingAssignment.status` uses `declined` while driver `reject` action also sets `declined` (consistent), but no reassignment/expiry workflow exists. | Driver rejection dead-ends; no automatic reassignment path. | Documented as outstanding requirement; no workflow invented (business rules unconfirmed). |

## 4. Security findings

- No hardcoded passwords, database credentials, Supabase service-role keys, JWT signing secrets, API keys, or payment credentials were found in tracked source files.
- `base.py` rejects `SECRET_KEY` values that are empty or start with `replace_with_`.
- Authentication derives identity from verified Supabase JWT claims, not client-supplied IDs.
- Rate limiting configured at REST Framework level (anon/user).
- `production.py` enforces `SECURE_SSL_REDIRECT`, secure/session cookies, `SECURE_PROXY_SSL_HEADER`.
- Remaining risks: Supabase JWT verification has not been validated against a live Supabase project (no credentials available); RLS and grants were not executed/tested; service-role key must never be placed in `.env` or frontend builds; no secret redaction in logging configured.

## 5. Database

- All 18 models are `managed = False`; schema ownership remains with PostgreSQL/Supabase.
- Table mappings documented in `docs/database-schema.md`.
- `db_table` corrected to standard `public.table` form.
- No migrations exist (unmanaged models, schema owned externally). No destructive migration was run.
- Live database unverified: no PostgreSQL credentials available in workspace.

## 6. Test results

- `manage.py check`: 0 issues.
- `pytest`: 33 passed, 0 failed, 0 skipped.
- Database-backed integration tests cannot run without a provisioned PostgreSQL/Supabase test database and `DATABASE_URL`.

## 7. Recommendations

1. Provision a test Supabase/PostgreSQL database and run database-backed integration tests before any production deployment.
2. Verify RLS policies and grants against customer/driver/company roles.
3. Rotate any credential that may have existed in Git history (none found in current tree).
4. Confirm `business_user` and `admin` role semantics with product before enabling fleet/admin/business portals.
5. Implement payment provider callbacks only after provider selection and documented security mechanism.
