# Current Backend Architecture Audit — Swift Salone

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** `https://github.com/fodayjr432-creator/SWIFT_SALONE-BACKEND-Kamzy.git`  
**Project stage:** Backend engineering, architecture organisation and application integration preparation  
**Audit type:** Read-only Phase A repository audit and baseline verification  
**Date:** 2026-12-26  
**Status:** Audit complete. No application code, models, URLs, migrations, or infrastructure were moved or restructured for this audit. This report and the accompanying target proposal are documentation only.  
**Decision required:** Review checkpoint approval before Phase C/D structural changes.

---

## 0. Executive summary

Swift Salone currently uses a **modular monolith**: one Python/Django/DRF project with domain apps under `apps/`, one API mounted under `/api/v1/`, Supabase Auth for identity, and PostgreSQL/Supabase as the intended authoritative database. The codebase is functional and has a broad automated suite: **96 tests passed, 0 failed** in the latest independent run (83 at the Phase A baseline; C2 added five regression tests; C3 added five booking service tests; C4 added three integration façade tests).

The intended polyglot direction is not implemented. There are no Rust or C++ source/build files, no Redis package/configuration/code, no Celery/worker, no Docker/Compose, no migrations, and no committed SQL schema file. The domain models are all `managed = False`, so PostgreSQL/Supabase owns the schema externally; Django does not create or alter domain tables.

The main architectural issue is not the absence of a monolith. It is that the existing API surfaces are shared and mixed rather than organised into clear integration boundaries for the five applications, while most business rules remain in view methods rather than a dedicated service layer. There are also concrete permission and mutation gaps, business-rule gaps, stale/contradictory documentation, and test coverage gaps for several important edges.

The recommended direction is a pragmatic modular monolith that preserves the working Django domain apps, adds thin application-integration packages/contracts for the five applications, extracts shared use-case services gradually, and hardens authorization/mutations before any large move. Rust, C++, Redis, microservices, and the future PostgreSQL schema implementation should remain evidence-gated and out of this milestone.

---

## 1. Scope, method, and baseline

### 1.1 Scope inspected

- Repository root, `.gitignore`, `.env.example`, `README.md`, `pyproject.toml`, and `requirements.txt`.
- `config/` settings, URL configuration, WSGI/ASGI entry points.
- `api/v1/urls.py` and all app URL modules.
- All Django apps: `accounts`, `organizations`, `customers`, `drivers`, `vehicles`, `bookings`, `trips`, `deliveries`, `payments`, `notifications`, `location_tracking`, `audit`, and `common`.
- Models, serializers, API views, actions, permissions, and service helpers.
- All tests under `tests/` and the test schema setup.
- Documentation under `docs/`, including existing architecture, polyglot, requirements, security, deployment, testing, and application reports.
- Presence/absence of Rust, C++, Redis, Celery, Docker/Compose, migrations, SQL schema files, and environment secrets.

### 1.2 Method

- Read source and configuration directly; did not rely only on existing documentation.
- Inspected model metadata (`managed`, `db_table`), serializers, view permissions, actions, URL patterns, and tests.
- Searched for Rust/C++/Redis/Celery/Docker/migrations/SQL files.
- Ran the available verification commands against the disposable local PostgreSQL test environment.
- Did not connect to Supabase, a production database, payment providers, or external services.
- Git CLI is not installed in this environment, so branch/commit/status/history operations were unavailable. No commit, merge, push, deployment, or checkpoint was created.

### 1.3 Independent baseline verification

| Check | Command / method | Actual result |
|---|---|---|
| Python compilation | `python -m compileall -q apps config api tests` | `COMPILE_OK` |
| Django system check | `python manage.py check` with test environment | `System check identified no issues (0 silenced).` |
| Migration consistency | `python manage.py makemigrations --check --dry-run` | `No changes detected` |
| Full test suite | `python -m pytest -o addopts="" -q` with `RUN_DB_TESTS=1` and disposable PostgreSQL | `96 passed, 0 failed` (83 at audit baseline; C2 added 5; C3 added 5 booking service tests; C4 added 3 integration façade tests) |
| Rust compilation/tests | No Rust sources or Cargo project | Not applicable |
| C++ build/tests | No C++ sources or build files | Not applicable |
| Redis-dependent tests | No Redis integration/code/config | Not applicable |

Test environment used for the DB-backed run: disposable PostgreSQL 18 on `127.0.0.1:5433`, database `swift_salone_test`, with a test-only schema created from the unmanaged models by `tests/conftest.py`. This is not production and does not validate Supabase DDL, constraints, indexes, triggers, RLS, grants, or live JWT verification.

### 1.4 Limitations of this audit

- The authoritative Supabase/PostgreSQL DDL, RLS policies, grants, and production data were not available or inspected.
- Live Supabase JWT verification, JWKS rotation, issuer/audience behavior, and token revocation were not exercised; authentication tests use mocked verification and local `SupabaseUser` fixtures.
- Payment provider behavior, external notification channels, file uploads, realtime transports, and load/security testing were not performed.
- No production deployment, security sign-off, database implementation, merge, commit, or push was performed.
- Git history/branch state could not be inspected because the Git executable is unavailable.

---

## 2. Existing directory structure

### 2.1 Root

```text
SWIFT_SALONE-BACKEND-Kamzy/
├── .env.example
├── .git/                     # metadata present; Git CLI unavailable
├── .pytest_cache/
├── __pycache__/
├── api/
│   └── v1/
│       ├── __init__.py
│       └── urls.py
├── apps/
│   ├── accounts/
│   ├── audit/
│   ├── bookings/
│   ├── common/
│   ├── customers/
│   ├── deliveries/
│   ├── drivers/
│   ├── location_tracking/
│   ├── notifications/
│   ├── organizations/
│   ├── payments/
│   ├── trips/
│   ├── vehicles/
│   └── __init__.py
├── config/
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py
│   ├── __init__.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── development.py
│       └── production.py
├── docs/
├── manage.py
├── pyproject.toml
├── requirements.txt
├── tests/
└── README.md
```

There are no root-level `core/`, `services/`, `polyglot/`, `infrastructure/`, `contracts/`, or application folders such as `apps/customer-mobile/`. There is no `docker-compose.yml`, `Dockerfile`, `CONTRIBUTING.md`, or `CHANGELOG.md`. There are no Django `migrations/` directories and no committed `.sql` schema file.

### 2.2 Application package contents

| App | Models | API/serializers/URLs | Notes |
|---|---|---|---|
| `accounts` | `UserProfile`, `UserProfileProxy` | None | Identity profile model; Supabase `sub` resolves to `auth_user_id`. |
| `organizations` | `TransportCompany`, `CompanyUser` | `api/views.py`, `serializers.py`, `services.py`, `urls.py` | Fleet/me/companies/vehicles/assignments APIs live here. |
| `customers` | `CustomerProfile`, `CustomerAddress` | `api/views.py`, `serializers/profile.py`, `urls.py` | Profile/address APIs. |
| `drivers` | `DriverProfile` | `api/views.py`, `serializers/`, `pagination.py`, `urls.py` | Assignment dashboard, profile/availability, location API. |
| `vehicles` | `Vehicle`, `DriverVehicleAssignment` | None | Model-only; fleet APIs are in `organizations`. |
| `bookings` | `Booking`, `BookingStop`, `BookingAssignment` | `api/views.py`, `serializers/booking.py`, `urls.py` | Booking create/cancel/assign and nested stops. |
| `trips` | `Trip`, `TripStatusHistory` | `api/views.py`, `serializers/trip.py`, `urls.py` | Start/complete/cancel and status history. |
| `deliveries` | `DeliveryRequest`, `DeliveryItem`, `DeliveryProof` | `api/views.py`, `serializers/`, `urls.py` | Delivery lifecycle and proof metadata. |
| `payments` | `PaymentMethod`, `Payment`, `PaymentTransaction`, `Refund` | `api/views.py`, `urls.py` | Cash settlement, refund request, payment methods. |
| `notifications` | `Notification` | `api/views.py`, `serializers.py`, `services.py`, `templates.py`, `urls.py` | In-app inbox/read actions and static templates. |
| `location_tracking` | `DriverLocationUpdate` | None | Model-only; driver location API is in `drivers`. |
| `audit` | `AuditLog` | `services.py`, `models.py` | Audit writes; no read/export API. |
| `common` | None | `authentication.py`, `permissions.py`, `exception_handler.py`, `views.py`, `urls.py` | Shared auth, permissions, errors, health/readiness/auth-status. |

Most API subpackages (`bookings/api`, `trips/api`, etc.) work as implicit namespace packages; some lack `__init__.py`. This is not a current functional blocker but should be reviewed during packaging/cleanup.

---

## 3. Current technology stack vs intended direction

### 3.1 Actual stack

| Technology | Actual status | Evidence / notes |
|---|---|---|
| Python 3.11.9 | Implemented | Runtime; project requires `>=3.11`. |
| Django 5.2.19 | Implemented and operational | `INSTALLED_APPS`, middleware, DRF, Spectacular. |
| Django REST Framework 3.16.1 | Implemented and operational | Views, serializers, permissions, throttling, pagination. |
| PostgreSQL/Supabase | Target/external; not live-verified | `DATABASE_URL` required; models `managed=False`; tests use disposable PostgreSQL 18. |
| Supabase Auth/JWT | Integration code; live verification not tested | `SupabaseAuthentication` verifies RS256 via JWKS, issuer/audience/expiry, resolves `sub` to `UserProfile`. Tests mock JWKS. |
| psycopg | Present | PostgreSQL driver dependency. |
| Redis | Not installed/configured/used | No package, code, config, keys, queues, or tests. |
| Celery/worker | Not present | No package, app, broker, or task queue. |
| Rust | Not present | No `.rs`, `Cargo.toml`, build, or tests. |
| C++ | Not present | No `.cpp/.cc/.cxx/.h/.hpp`, build, or tests. |
| Docker/Compose | Not present | No Dockerfile/Compose/infrastructure files. |
| Migrations | None | No `migrations/` directories; all domain models `managed=False`. |
| SQL schema | Not present in repository | README references a Supabase schema file that is not in the workspace; schema is external/assumed. |
| Git | Metadata present, CLI unavailable | No branch/commit/history operations. |

### 3.2 Implemented vs documented vs planned

**Implemented and operational in the current test environment**
- Django/DRF modular monolith and REST API.
- Supabase JWT verification code and local authentication tests.
- Booking creation/cancellation/assignment, trip start/complete/cancel, delivery lifecycle, cash settlement, refund requests, fleet vehicle/assignment APIs, notifications, profile/address APIs.
- C2 authorization/mutation hardening: pending-account denial, booking mutation guards, profile pk resolution, fleet assignment PATCH removal, `IsFleetManager` owner/manager alignment, and `/fleet/me/` membership fix.
- Model-level constraints/relationships and transactional workflows where implemented.
- Automated tests: 88 passing, including DB-backed workflow, concurrency, permission, serializer, route, authentication, readiness, and C2 hardening tests.

**Implemented but not integration-tested**
- Live Supabase JWT/JWKS verification, key rotation, issuer/audience/revocation behavior.
- Production PostgreSQL/Supabase DDL, constraints, indexes, triggers, RLS, grants, and privileges.
- Payment provider flows/callbacks (cash-only/refund-request workflow currently).
- External notification channels, realtime delivery, file uploads, and provider webhooks.

**Documented but not implemented**
- Rust, C++, Redis, Celery/background workers, microservices, API gateway, message/event contracts, application integration packages, platform-admin/dispatch APIs, driver verification/onboarding, fare/earnings engines, file uploads, realtime tracking, ratings/support, reports/audit read APIs, membership CRUD, approval workflows, and production deployment/observability.

**Not in this milestone**
- Future PostgreSQL schema implementation/migrations, production deployment, merge, commit, push, or security sign-off.

---

## 4. Application modules and responsibilities

### 4.1 Domain modules

- `accounts`: `UserProfile` and proxy. Supabase Auth owns credentials; Django resolves the authenticated profile by `auth_user_id`. No credential storage.
- `organizations`: `TransportCompany` and `CompanyUser` with roles `owner`, `manager`, `dispatcher`, `staff`. Also owns fleet/company/vehicle/assignment APIs and role helpers.
- `customers`: `CustomerProfile` and `CustomerAddress`; customer-scoped profile/address APIs.
- `drivers`: `DriverProfile` with verification/availability/rating; assignment dashboard, availability, and location APIs.
- `vehicles`: `Vehicle` and `DriverVehicleAssignment`; model-only. Vehicle/driver-vehicle assignment APIs are exposed through `organizations`.
- `bookings`: `Booking`, `BookingStop`, `BookingAssignment`; booking creation, nested stops, cancellation, fleet assignment, and driver acceptance logic.
- `trips`: `Trip` and `TripStatusHistory`; trip start/complete/cancel, assignment activation, status history, and audit.
- `deliveries`: `DeliveryRequest`, `DeliveryItem`, `DeliveryProof`; delivery create/update/cancel, fleet assignment, pickup/in-transit/delivered, and proof metadata.
- `payments`: `PaymentMethod`, `Payment`, `PaymentTransaction`, `Refund`; payment history/method CRUD, cash settlement, refund requests.
- `notifications`: `Notification`; in-app inbox, read/unread actions, static template catalog, best-effort creation.
- `location_tracking`: `DriverLocationUpdate`; model-only; driver location write/read API is in `drivers`.
- `audit`: `AuditLog`; append-style audit writes from critical workflows; no API.
- `common`: authentication, permissions, exception handling, health/readiness/auth-status.

### 4.2 API composition

`api/v1/urls.py` includes common routes, customer routes, booking/trips/deliveries/payments/drivers/notifications/fleet routes, Spectacular schema, Swagger, and ReDoc. Booking and trips are included twice under canonical and compatibility aliases:

- `/api/v1/bookings/` and `/api/v1/bookings/bookings/`
- `/api/v1/trips/` and `/api/v1/trips/trips/`

The aliases are intentional for compatibility and are covered by route-equivalence tests. They also duplicate URL patterns and increase documentation/contract surface. DRF format-suffix patterns are present (`.json`, etc.) in several routers.

---

## 5. Shared business services and ownership

### 5.1 What is shared

- Authentication and base permissions in `apps/common`.
- Notification creation in `apps/notifications/services.py` and a static template catalog in `apps/notifications/templates.py`.
- Audit writes in `apps/audit/services.py`.
- Company/vehicle helper functions in `apps/organizations/services.py`.
- Domain models and business workflows in `bookings`, `trips`, `deliveries`, `payments`, `organizations`, and `vehicles`.
- Customer/driver profile and location models in `customers`/`drivers`/`location_tracking`.

### 5.2 Where business logic actually lives

Most use-case logic is implemented directly in view methods:

- Booking create/cancel/assign in `apps/bookings/api/views.py`.
- Trip start/complete/cancel and history in `apps/trips/api/views.py`.
- Delivery assign/pickup/in-transit/delivered/cancel in `apps/deliveries/api/views.py`.
- Cash settlement/refund request in `apps/payments/api/views.py`.
- Fleet vehicle/assignment create/update/unassign in `apps/organizations/api/views.py`.
- Driver accept/reject/availability/location in `apps/drivers/api/views.py`.
- Notification read actions and template listing in `apps/notifications/api/views.py`.

There is no central service layer for bookings/trips/deliveries/payments. `services.py` exists only for organizations, notifications, and audit. This is a maintainability and reuse risk: cross-application use cases are implemented per view, with some parallel logic for booking vs delivery assignment and cancellation.

### 5.3 Data ownership and coordination

- One domain owns writes for its records: bookings, trips, deliveries, payments, notifications, vehicles/assignments, companies/memberships, profiles/locations, audit.
- Cross-domain workflows coordinate in-process within the monolith, usually in a database transaction with row locks where applicable.
- Notifications and audit are side effects of domain actions; notification creation is best-effort and failures are logged without rolling back business state. Audit writes are intended to be in the same transaction as critical state changes.
- Redis/cache is absent, so there is no cache/queue/event source of truth to reconcile.
- No platform-admin/dispatch domain exists; `IsAdmin`/`IsBusinessUser` currently mean company owner.

### 5.4 Duplication observed

- Role/company helper logic exists in `apps/organizations/services.py` and again in `apps/organizations/api/views.py` (`_membership`, `_managed_company_ids`, `WRITE_ROLES`, `READ_ROLES`).
- Booking assignment and delivery assignment workflows are similar but separate: create offered assignment, check duplicate active/existing offers, update booking/delivery status, notify customer/driver, audit.
- Booking cancellation and trip cancellation both cancel assignments/bookings and write notifications/audits, with different scope/status rules.
- Fleet vehicle create/update logic and notification rendering are repeated across views.
- Permission classes exist, but some views use manual membership/role checks instead of declaring those classes, creating two authorization styles.

Some duplication reflects differing domain rules; it is not all removable. The recommendation is to extract stable shared primitives (role checks, transaction/unit-of-work helpers, notification/audit helpers, assignment state transitions) rather than blindly merging domain-specific rules.

---

## 6. Five-application integration mapping

| Application | Current primary surface | Shared domains used | Current status / gaps |
|---|---|---|---|
| Customer Mobile | `/api/v1/customers/`, `/api/v1/bookings/`, `/api/v1/trips/`, `/api/v1/deliveries/`, `/api/v1/payments/`, `/api/v1/notifications/` | Accounts/customers/bookings/trips/deliveries/payments/notifications | Profile/addresses/bookings/deliveries/cash/refunds/notifications implemented. Pending: signup/profile provisioning, ratings/support, uploads, live payments, realtime tracking. |
| Driver Mobile | `/api/v1/drivers/`, `/api/v1/trips/`, `/api/v1/payments/cash/`, `/api/v1/notifications/` | Accounts/drivers/bookings/trips/location_tracking/notifications | Profile/availability/location/assignments/trips/cash implemented. Pending: onboarding/verification, earnings, reassignment/expiry, realtime. |
| Fleet Management Portal | `/api/v1/fleet/`, `/api/v1/bookings/{id}/assign/`, delivery assign | Organizations/vehicles/drivers/bookings/deliveries | Memberships/vehicles/assignments/dispatch implemented. Pending: membership/company CRUD, verification/approval, reports, assignment expiry/reassignment. |
| Notification Management Portal | `/api/v1/notifications/` (inbox/read/templates) | Notifications/audit | In-app inbox/read/unread/templates implemented. Pending: admin/template/category/audience management, channels, delivery status/retry. |
| Delivery Management Portal | `/api/v1/deliveries/delivery-requests/`, assign/progress/proof, `/api/v1/bookings/` | Bookings/deliveries/drivers/vehicles/payments/notifications | Create/list/update/cancel/assign/pickup/in-transit/delivered/proof metadata implemented. Pending: file uploads, items creation via API, pricing, reporting, business org/transactions. |
| Administration & Dispatch (legacy/existing) | No API | Accounts/organizations/bookings/trips/deliveries | Platform-admin/dispatch role model and oversight APIs absent. Existing documentation retained; no functionality silently deleted. |
| Business Customer & Delivery (legacy docs) | `/api/v1/deliveries/` scoped to customer | Bookings/deliveries | Delivery API exists; business organisation/account management, transactions, reporting absent. |

There are no application-specific Django apps/integration packages for these five applications. The current API modules are domain-oriented and shared; the application documentation describes integration expectations, but the code does not yet have app-specific API/DTO/permission/test boundaries.

---

## 7. API architecture

### 7.1 Conventions

- Base: `/api/v1/`.
- REST/JSON; DRF routers; page-number pagination default 25; driver assignment list defaults to a plain list unless `page`/`page_size` is supplied.
- Authentication: Supabase Bearer JWT via `SupabaseAuthentication`.
- Permissions: default `IsSupabaseAuthenticated` + `IsActiveAccount`; many views add `IsCustomer`/`IsDriver` or manual checks.
- Throttling: default anon 60/min, user 120/min via DRF; no endpoint-specific throttles yet.
- Schema: drf-spectacular at `/api/v1/schema/`; Swagger `/api/v1/docs/`; ReDoc `/api/v1/redoc/`.
- Errors: custom handler wraps DRF responses in `{"error": {"code": ..., "message": ..., "details": ...}}`; unexpected 500s are masked.
- Versioning: `/api/v1/` only; no `/api/v2/` or formal version negotiation yet.
- Format suffixes: several routers support DRF format suffixes; this is extra surface and should be reviewed.

### 7.2 Main endpoint groups

| Group | Main paths | Roles/notes |
|---|---|---|
| Health | `/api/v1/health/`, `/api/v1/ready/`, `/api/v1/auth/` | Public/readiness; readiness checks DB and masks errors. |
| Customer profile/addresses | `/api/v1/customers/profile/` (GET/PUT/PATCH; detail pk ignored), `/api/v1/customers/profile/me/`, `/api/v1/customers/addresses/` CRUD | Customer-scoped; update supports DOB/photo path/language. Canonical update is `/profile/me/`. |
| Bookings | `/api/v1/bookings/` GET/POST; detail GET/PUT/PATCH/DELETE; `/assign/` (fleet owner/manager); `/cancel/` (customer) | Customer create/list/retrieve/cancel; fleet assign; customer update/delete inherited with status gaps; compatibility alias `/bookings/bookings/`. |
| Trips | `/api/v1/trips/` GET list/detail; `/start/`, `/complete/` (driver); `/cancel/` (assigned driver or customer before start) | Driver/customer scoped; status history/audit/notifications; alias `/trips/trips/`. |
| Driver assignments/profile/location | `/api/v1/drivers/driver/assignments/` (GET; opt-in pagination), `/driver/{id}/accept|reject/`, `/driver/profile/` GET/PATCH availability, `/api/v1/drivers/location/` POST/GET | Driver-scoped; location validation and ownership; accept/reject state guards. |
| Deliveries | `/api/v1/deliveries/delivery-requests/` GET/POST; detail GET/PUT/PATCH/DELETE (customer; DELETE cancels only when requested); `/assign/`, `/pickup/`, `/in_transit/`, `/delivered/`, `/cancel/` | Customer create/list/update/cancel; fleet assign; driver/ops progress; picked-up cancel restricted to ops. |
| Payments | `/api/v1/payments/` GET; `/api/v1/payments/payment-methods/` CRUD; `/api/v1/payments/cash/` POST; `/api/v1/payments/refunds/` POST | Customer history/methods; driver/ops cash settlement; customer/ops refund request; cash-only, no provider callbacks. |
| Notifications | `/api/v1/notifications/` GET; detail retrieve; `/mark_read/`, `/mark-all-read/`, `/unread_count/`; `/templates/` | User-scoped; static template catalog; no admin/dynamic templates/channels. |
| Fleet | `/api/v1/fleet/me/`; `/fleet/companies/`, detail, company vehicles/add, drivers, assignments; `/fleet/vehicles/` detail GET/PUT/PATCH; `/fleet/assignments/` GET/create/PATCH, `/unassign/` | Owner/manager writes; member reads; org-scoped; duplicate active assignment checks; audit writes. |

### 7.3 API observations

- The API is functional and well covered by route/permission/workflow tests at a high level, but it is not divided into five application integration modules.
- Several views use manual authorization inside actions rather than DRF permission classes; this is valid but harder to audit consistently.
- The customer booking detail route supports PUT/PATCH/DELETE; see security findings.
- `CustomerProfileViewSet.get_object` ignores the URL pk and returns the caller's profile; `/profile/{id}/` is a legacy ambiguity.
- Compatibility aliases and format suffixes increase the contract surface; route tests protect equivalence but do not prevent future drift.
- No OpenAPI schema is committed; `/schema/` generates at runtime. No app-specific contract files exist.

---

## 8. Authentication and permission architecture

### 8.1 Flow

1. Client sends `Authorization: Bearer <Supabase JWT>`.
2. `SupabaseAuthentication` parses the header, verifies RS256 signature through a cached JWKS client, enforces issuer/audience/expiry/required claims, rejects missing/invalid `sub`, and resolves `UserProfile` by `auth_user_id`.
3. It rejects `suspended`/`closed` accounts at authentication time.
4. DRF permission classes and view-level checks determine access; querysets/actions scope by customer/driver/company.
5. Writes use explicit serializers, server-resolved foreign keys, status guards, row locks, and audit/notification side effects where implemented.

### 8.2 Permission classes and roles

`apps/common/permissions.py` provides:

- `IsSupabaseAuthenticated`: authenticated user with a profile.
- `IsActiveAccount`: `account_status == "active"`.
- `IsCustomer` / `IsDriver`: profile type existence.
- `IsCompanyMember`: any company membership.
- `IsFleetManager`: any `company_role == "manager"` (owner not included).
- `IsBusinessUser` / `IsAdmin`: `company_role == "owner"` only.

Company roles are `owner`, `manager`, `dispatcher`, `staff`. There is no platform-admin role. Fleet write logic in views uses `owner`/`manager`; reads use all four. Some permissions use owner-only or manager-only classes, which is stricter or different from the helper logic; future endpoints using those classes may behave unexpectedly.

### 8.3 Findings and gaps

| ID | Finding | Evidence | Impact / recommendation |
|---|---|---|---|
| A1 | Some customer-facing endpoints omit `IsActiveAccount`; pending accounts may access them. Suspended/closed are rejected by the authentication class. | `BookingViewSet.cancel` (`apps/bookings/api/views.py:100`) uses `[IsSupabaseAuthenticated, IsCustomer]`; `CustomerProfileViewSet` (`apps/customers/api/views.py:16`) uses only `IsSupabaseAuthenticated`; `CustomerAddressViewSet` (`:66`) and `DeliveryRequestViewSet` (`apps/deliveries/api/views.py:66`) use `[IsSupabaseAuthenticated, IsCustomer]`. | Pending account could update profile/addresses/list bookings/deliveries or cancel a booking. Recommendation: enforce `IsActiveAccount` globally or add it consistently; add tests for pending/suspended states. |
| A2 | Customer can use inherited `UPDATE`/`PATCH`/`DELETE` on their own booking. `BookingSerializer` protects fare/status/customer/booking reference, but service type/addresses/notes/scheduling are writable; `destroy` hard-deletes. No status guard. | `BookingViewSet` (`apps/bookings/api/views.py:20`) is a `ModelViewSet`; no update/destroy override; `BookingSerializer` read-only fields. | Could modify a booking after dispatch or delete it, subject to FK constraints and cascade behavior. Recommendation: restrict updates/deletes to `requested`/`quoted`, use cancellation for lifecycle, add regression tests; consider removing hard delete. |
| A3 | `CustomerProfileViewSet.get_object` ignores the URL pk and returns the first profile for the caller. | `apps/customers/api/views.py:43-51`. | `/customers/profile/{id}/` returns the caller's profile regardless of id, which is ambiguous and can mislead clients. Recommendation: use `/profile/me/` as canonical, constrain/return 404 for mismatched id, or remove the detail route in a versioned change. |
| A4 | Role permission classes do not match the owner/manager fleet helper exactly. `IsFleetManager` is manager-only; `IsBusinessUser`/`IsAdmin` are owner-only. | `apps/common/permissions.py:56-86`; fleet views use `WRITE_ROLES = {"owner", "manager"}`. | Future endpoints using these classes may grant/Deny differently from intended fleet writes. Recommendation: document mapping, add owner-inclusive fleet class if needed, and align tests. |
| A5 | `DriverVehicleAssignmentViewSet` allows PATCH via `ModelViewSet` with an all-read-only serializer and no write-role check on update. | `apps/organizations/api/views.py:166`; `DriverVehicleAssignmentSerializer` fields are read-only. | No functional data change currently, but the method surface is inconsistent and could become dangerous if serializer fields are added. Recommendation: restrict methods or implement an explicit update with write-role/audit controls. |
| A6 | Business-rule gaps in assignment/payment/refund/delivery workflows. | `Booking.assign` (`apps/bookings/api/views.py:136`) does not check driver verification/availability, vehicle approved/active, or cross-booking active assignment. `CashSettlementView` (`apps/payments/api/views.py:103`) accepts an arbitrary positive amount rather than requiring the final fare. `RefundRequestView` (`:185`) does not check payment status/approval. `DeliveryRequestViewSet.update` (`apps/deliveries/api/views.py:88`) allows edits in `assigned`/`picked_up`/`in_transit`. `PaymentMethodSerializer` has no unique default constraint. | Risk of invalid assignments, incorrect cash amounts, refunds on non-settled payments, delivery data changes after dispatch, and multiple default methods. Recommendation: define business rules and add tests/constraints; tie cash to fare unless explicit settlement rules exist; require verified/completed payment for refunds; decide delivery edit windows; add a default-method constraint/guard. |
| A7 | No platform-admin/dispatch role or oversight API. | Models/permissions have no platform-admin flag; `IsAdmin` is owner-only; docs state absent. | Admin/dispatch requirements remain blocked pending product/role confirmation. Do not invent an admin role. |
| A8 | Notification/audit side effects and error masking. | Notification creation catches/logs exceptions; audit writes are intentional side effects; exception handler masks 500 details. | Business state can succeed without a notification (by design) but audit failures may roll back critical writes if not handled; 500 details are masked. Recommendation: document guarantees, add tests for audit failure/notification failure, and keep masking. |

Overall, object-level scoping is generally present and tests cover several isolation/role cases. The main authorization risks are the omitted `IsActiveAccount` on some customer routes, inherited customer booking mutations, ambiguous profile pk, and class/helper role mismatches.

---

## 9. Testing architecture and baseline

### 9.1 Test inventory

| File | Tests | Focus |
|---|---:|---|
| `tests/test_serializers.py` | 13 | Booking create/read-only/stops, delivery mapping, removed-field rejection, metadata. |
| `tests/test_permissions.py` | 11 | Permission classes, profile reverse access, active account, Supabase auth, booking read-only fares. |
| `tests/test_authentication.py` | 11 | JWT header parsing, missing/malformed/missing-subject/invalid subjects, verification options, JWKS caching. |
| `tests/test_database_workflows.py` | 13 | Booking rollback/cancel guards, assignment accept/reject, trip start/complete/rollback, route equivalence, pagination. |
| `tests/test_new_workflows.py` | 19 | Driver profile/location, booking audit/notification/cancel, fleet isolation/vehicles/assignments/unassign/write roles, booking assign/accept, delivery workflow/proof/blocking, cash idempotency/refunds, profile/notifications/trip cancel, C2 authorization/mutation hardening. |
| `tests/test_optimisation.py` | 9 | Query ordering/selection, route equivalence, metadata. |
| `tests/test_concurrency.py` | 1 | Concurrent assignment accept: one winner. |
| `tests/test_readiness.py` | 2 | Readiness 200/503 and no DB error leakage. |
| `tests/test_api_routes.py` | 2 | Health/auth-status. |
| `tests/test_routes.py` | 6 | Booking/trip canonical and compatibility route contracts. |
| `tests/test_api_integration.py` | 1 | Placeholder assertion that an API root is not implemented. |
| **Total** | **96** | Latest run: `96 passed, 0 failed`; audit baseline was 83 before C2. |

### 9.2 Test environment and limitations

- DB-marked tests require `RUN_DB_TESTS=1` and `DATABASE_URL`; otherwise they are skipped. The suite without DB runs non-DB tests and skips DB-marked tests.
- `conftest.py` creates the unmanaged domain schema in the disposable test database using Django `schema_editor`. It does not validate production Supabase DDL, RLS, grants, or constraints.
- Authentication tests mock PyJWT/JWKS behavior; live Supabase token verification is not exercised.
- There is a placeholder API-root test (`test_api_integration.py`) that asserts a boolean; it should be replaced or an API root implemented intentionally.
- No tests currently cover address CRUD, payment-method CRUD edge cases, delivery cancellation edges beyond the covered paths, template catalog behavior, live JWT/RLS/grants, provider callbacks, load/performance, or security abuse cases.
- The test schema is derived from unmanaged models, so model field/relationship coverage is good, but database-level constraints/triggers/RLS are not.

### 9.3 Post-audit C2 remediation (authorization/mutation hardening)

C2 was implemented after the Phase A audit. It addressed A1-A5 without changing domain models, URLs, or the unmanaged schema. The current suite is 96 tests: 83 at the audit baseline plus 5 C2 regression tests, 5 C3 booking service tests, and 3 C4 integration façade tests.

| ID | C2 remediation | Verification |
|---|---|---|
| A1 | Added `IsActiveAccount` to `CustomerProfileViewSet`, `CustomerAddressViewSet`, `DeliveryRequestViewSet`, and the booking cancel action. | `C2AuthorizationHardeningTests.test_pending_customer_cannot_use_protected_endpoints`; pending/suspended/closed cases in `test_permissions.py`. |
| A2 | Restricted customer booking `PATCH`/`PUT`/`DELETE` to `requested`/`quoted` with no `offered`/`accepted`/`active` assignment; added update/partial_update/destroy guards. | `test_customer_can_modify_booking_before_dispatch_and_not_after` covers requested, quoted-clean, offered, quoted-with-offer, PATCH, and DELETE. |
| A3 | `CustomerProfileViewSet.get_object` now resolves `/profile/<pk>/` by pk and returns 404 on mismatch; `/profile/me/` still resolves the authenticated profile. | `test_profile_detail_uses_pk_and_me_uses_authenticated_profile`. |
| A4 | `IsFleetManager` now includes owner and manager; unit tests cover owner/manager allow and dispatcher/staff deny. | `test_permissions.py::test_fleet_manager_allows_owner_and_manager`, `test_fleet_manager_denies_dispatcher_and_staff`. |
| A5 | Removed PATCH from `DriverVehicleAssignmentViewSet`; assignment creation/unassign remain POST with write-role checks. | `test_fleet_assignment_patch_is_not_allowed` expects 405. |
| Extra | Fixed `/fleet/me/` to use the correct `company_memberships` reverse accessor (it previously used `company_users` and returned 500). | `test_fleet_me_returns_memberships_for_owner_and_manager`. |

Full suite: **96 passed, 0 failed** with `RUN_DB_TESTS=1` on disposable PostgreSQL. `manage.py check` reports 0 issues; `makemigrations --check --dry-run` reports no changes; compileall is clean. No deploy/merge/commit/push/database implementation/security sign-off was performed.

---

## 10. Dependencies and coupling

### 10.1 Observed dependencies

- `accounts.UserProfile` is referenced by most domain models and auth/permissions.
- `organizations.TransportCompany` is referenced by vehicles and company memberships.
- `customers.CustomerProfile` is referenced by bookings/deliveries/payments/notifications.
- `drivers.DriverProfile` is referenced by booking/trip/delivery assignments, location updates, and fleet assignments.
- `vehicles.Vehicle` and `DriverVehicleAssignment` are referenced by bookings/trips/deliveries and fleet APIs.
- `bookings.Booking` is referenced by trips/deliveries/payments; `trips.Trip` has a one-to-one booking; `deliveries.DeliveryRequest` has a one-to-one booking; payments reference bookings/users.
- `notifications.Notification` and `audit.AuditLog` are side-effect tables written by other domains.
- `common` provides auth/permissions/exceptions; `api/v1` composes app URLs.

### 10.2 Coupling observations

- The monolith uses one database and in-process transactions; cross-domain consistency is achieved by coordination in views/service helpers, not events/queues. This is appropriate for the MVP but concentrates transaction and side-effect logic in views.
- `organizations` owns both company/membership and fleet/vehicle/assignment APIs; `vehicles` owns the models. This split is a maintenance boundary risk.
- `drivers` owns location APIs while `location_tracking` owns the model; similar split.
- `payments` and `notifications` have their own APIs; `deliveries` and `bookings` share assignment/booking concepts; `trips` depends on bookings/assignments.
- No circular imports were observed during inspection; imports are direct and intentional. Future service extraction should define boundaries to avoid reverse dependencies.
- Settings/URL composition is centralized; `config/settings/base.py` requires `DATABASE_URL` and a secret at import. There is no cached/Redis settings or background task configuration.
- Tests depend on the test-only schema creation and disposable PostgreSQL; they do not test migrations or production DDL.

### 10.3 Missing infrastructure

No Redis, Celery/worker, Docker/Compose, message broker, OpenAPI commit, migration directory, SQL schema, or deployment configuration exists. Therefore there are no Redis/queue/worker tests; such tests are not applicable today.

---

## 11. Architectural weaknesses and implementation gaps

| ID | Weakness / gap | Evidence | Impact | Recommendation |
|---|---|---|---|---|
| W1 | No application-integration packages/contracts for the five applications; API surfaces are domain-shared/mixed. | `api/v1/urls.py`; app routers; no `apps/integrations` or equivalent; docs only. | Frontend integration boundaries are harder to locate/protect; changes can affect multiple apps unexpectedly. | Add thin integration packages with app-specific URLs/DTOs/permissions/tests, or repoint existing routers through integration façades; preserve behavior. |
| W2 | Business logic is mostly in views; no central service layer. | Booking/trip/delivery/payment/fleet view methods; only organizations/notifications/audit have `services.py`. | Reuse, transaction consistency, testing, and ownership are harder; cross-app changes risk duplication. | Extract stable use cases/services with transactions/unit-of-work; keep views as orchestration; add service tests. |
| W3 | Permission/mutation inconsistencies: pending access, inherited booking update/delete, profile pk ambiguity, fleet assignment PATCH, role class/helper mismatch. | See A1-A5. | Authorization/data-integrity risk and client confusion. | Harden permissions/mutations; add regression tests; version/remove ambiguous routes. |
| W4 | Business-rule gaps: assignment eligibility, cash amount, refund status/approval, delivery edit window, default payment method. | See A6. | Invalid financial/operational state; support/security exposure. | Define rules, enforce in serializers/services/DB where appropriate, add tests. |
| W5 | Domain/API ownership split: `vehicles` model-only but fleet APIs in `organizations`; `location_tracking` model-only but location API in `drivers`. | `apps/vehicles`, `apps/location_tracking`, `apps/organizations/api/views.py`, `apps/drivers/api/views.py`. | Developers must search multiple apps; ownership unclear. | Document ownership now; later move/add API/serializer layers to owning domains or introduce service interfaces, with compatibility and tests. |
| W6 | Stale/contradictory documentation: some architecture docs say fleet/business APIs are absent or payments/notifications are model-only, while code has them. | `docs/architecture/backend-architecture.md`, `modular-architecture.md`; earlier reports. | New engineers get wrong guidance; audit/traceability confusion. | Treat this report/target proposal as current; mark/replace stale sections; run a docs consistency pass after approval. |
| W7 | No migrations/schema file; all models `managed=False`; README references a missing SQL schema file. | `managed=False` across models; no `migrations/`; no `.sql`; README reference. | Future PostgreSQL integration needs an approved schema/ownership/migration/rollback plan; Django cannot manage DDL. | Produce future-database-readiness and schema ownership/ migration policy; obtain approved DDL/RLS/grants; do not run migrations against production. |
| W8 | No Redis/queues/background workers; notifications are best-effort; no outbox/event contracts. | No Redis/Celery; notification service catches exceptions; audit service; docs. | Notification delivery/reliability, scale, and event-driven integration are limited; critical state remains in DB. | Keep DB authoritative; design outbox/worker only with measured need; document failure/recovery; add tests if adopted. |
| W9 | No polyglot components or build/test boundaries. | No Rust/C++ files/deps; assessments only. | Future native components would need contracts, benchmarks, deployment, and tests. | Keep Python primary; create evidence-gated assessments/contracts only; do not add components without approval. |
| W10 | Test gaps: address CRUD, payment-method CRUD, delivery cancel edges, template catalog, live JWT/RLS/providers, load/security. | Test inventory/limitations. | Uncovered edges and unverified production assumptions. | Add targeted regression tests and external verification plans; never replace real tests with placeholders. |
| W11 | No platform-admin/dispatch APIs/role model; existing admin/dispatch docs are explicitly unimplemented. | Models/permissions/docs. | Admin/dispatch requirements remain blocked; avoid inventing role. | Confirm role/business requirements; implement only after approval with tests. |
| W12 | Missing product features: onboarding/verification, fares/earnings, provider payments, uploads, realtime, ratings/support, reports/audit read, membership/approval workflows. | Models/views/docs. | Product scope gaps; some may be future-phase. | Prioritize with product; document as unimplemented; add contracts/tests when implemented. |
| W13 | Deployment/observability: no Docker/CI/metrics/tracing/alerting; production settings exist but are not exercised. | Config/docs. | Operational readiness incomplete; no load/failover evidence. | Add runbooks/CI/observability and load/security tests before production; no deployment now. |
| W14 | Git/checkpoint limitation: Git CLI unavailable; no branch/commit/checkpoint. | Environment. | Cannot create recoverable branch/checkpoint or inspect history; structural changes need an external backup/process. | Use an available Git/VC workflow before structural changes; take a repository archive/backup if Git remains unavailable. |

---

## 12. Duplicated functionality

Concrete duplication/parallelism:

1. Company/role membership checks in `apps/organizations/services.py` and `apps/organizations/api/views.py`.
2. Booking vs delivery assignment creation: duplicate offer/active checks, status updates, notifications, and audit patterns (domain differences remain).
3. Booking vs trip cancellation: both update booking/assignment/trip status, write history/audit, and notify; rules differ by scope/status.
4. Fleet vehicle create/update logic and role checks duplicated across view helpers and organization services.
5. Permission checks via classes vs manual membership/role logic in different views.
6. Customer profile retrieval/`me` and address scoping patterns vs other profile views.
7. Notification template rendering/catalog used across multiple workflows (intended reuse, but template catalog is static and business-specific).

Some duplication is unavoidable because booking, delivery, and trip domains have different state machines. The recommendation is to extract shared primitives and use-case orchestration, not to force identical behavior.

---

## 13. Missing integration boundaries

- No five-application backend integration packages or contract modules; no application-specific serializers/DTOs, permission modules, or test packages.
- No explicit integration registry mapping each app to endpoints, permissions, data ownership, events, and tests.
- Customer/driver share booking/trip APIs; fleet owns company/vehicle/assignment APIs; deliveries and bookings share assignment/booking concepts; payments/notifications are shared. This is efficient for a monolith but blurs application boundaries.
- Notification portal has only user inbox/read/templates; no admin/template/category/audience/channel management separation.
- Delivery portal shares customer/delivery/booking/payment APIs; no separate business-delivery organization/transaction/reporting boundary.
- Fleet API lives under `/fleet/` but code is in `organizations`; vehicle/driver models are separate apps.
- No platform-admin/dispatch boundary or role model; existing docs retain the area but no code.
- No event schemas, event registry, outbox, idempotency keys for non-payment state changes, or internal service contracts beyond in-process helpers.
- No app-specific API versioning/contract tests; compatibility aliases are the main compatibility mechanism.

Recommended boundary model: domain apps own data/business rules; integration packages own app-facing contracts, permission composition, request/response shaping, and app-specific tests; shared core owns auth/errors/logging/pagination; future events/outbox own asynchronous communication. Keep one writer per aggregate and avoid cross-domain direct writes.

---

## 14. Recommendations for improvement

### 14.1 Immediate / low-risk (after approval)

1. Treat this audit and the target proposal as the current architecture baseline; mark stale sections in existing docs.
2. Enforce `IsActiveAccount` consistently on customer-facing endpoints; add pending/suspended tests.
3. Restrict booking update/delete to safe pre-dispatch states; prefer cancellation; add tests for post-dispatch modification/deletion.
4. Resolve customer profile pk ambiguity: canonical `/profile/me/`, constrain/404 mismatched ids, or remove the detail route in a versioned change.
5. Restrict or explicitly implement `DriverVehicleAssignment` PATCH with write-role/audit controls; align role classes/helpers or document the mapping.
6. Add regression tests for address/payment-method CRUD, delivery cancel edges, template catalog, and permission edge cases; replace the placeholder API-root test or implement an API root intentionally.
7. Document current API/ownership gaps and the no-migrations/no-schema policy; do not run DDL against production.

### 14.2 Service-layer and integration-boundary work (Phase D, incremental)

1. Extract stable use-case services for booking create/cancel/assign, trip transitions, delivery lifecycle, cash/refund, and fleet assignment, with transactions/unit-of-work and explicit side-effect ordering.
2. Add app integration packages/façades for the five applications (and admin/dispatch only if approved) with app-specific URLs/DTOs/permissions/tests; keep domain models/logic and avoid duplicate business rules.
3. Clarify/move API ownership: company/membership vs vehicle/assignment vs location; use compatibility shims and route/contract tests.
4. Add business-rule enforcement for driver/vehicle eligibility, cross-booking assignment, cash fare reconciliation, refund status/approval, delivery edit windows, and default payment methods.
5. Add contract/route tests before/after any URL or serializer move; preserve compatibility aliases until a versioned deprecation is approved.

### 14.3 Future PostgreSQL / polyglot / Redis (evidence-gated)

1. Produce `docs/database/future-database-readiness.md` and a schema ownership/migration/rollback plan; obtain approved DDL/RLS/grants; do not provision/migrate production now.
2. Keep Python/Django primary. Revisit Rust/C++/Redis only with measured bottlenecks, contracts, failure/recovery design, tests, benchmarks, and approval.
3. If Redis/queues are adopted: PostgreSQL remains authoritative; define TTL/invalidation, outbox/idempotency, retries/dead letters, fail-open/fail-closed per use case, and outage tests.
4. Add load/performance, security/abuse, failover, and live Supabase/provider verification before production sign-off.

### 14.4 Documentation/onboarding

- Add required developer onboarding, project structure, coding standards, testing guide, five-application integration guides, future database readiness, polyglot responsibility/service-boundary docs, and final completion report.
- Add `CONTRIBUTING.md`, `CHANGELOG.md`, and keep `README.md` accurate about the missing schema file, unmanaged models, test environment, and limitations.
- Use consistent status labels and a single source of truth for endpoint/permission/test status.

---

## 15. Proposed target direction and migration map (summary)

The full proposal is in `docs/architecture/target-architecture.md` and `docs/architecture/architecture-migration-map.md`. In summary:

- Keep the working Django modular monolith and domain apps; do not blind-move them into the directive's flat tree.
- Add thin application-integration packages/façades for the five applications, plus optional admin/dispatch only if approved.
- Add a `core/` for shared auth/authz/config/exceptions/logging/API utilities, with compatibility re-exports from `apps/common` during transition.
- Add a service layer incrementally for stable use cases; keep domain apps as model/transaction owners and views as orchestration.
- Add contracts/OpenAPI/event/schema documentation; generate/commit artifacts deliberately.
- Subdivide tests as content exists; keep root tests as a compatibility path during transition.
- Add required five-app integration guides, developer onboarding, coding standards, testing guide, future database readiness, and final completion report.
- Do not create empty folders; create directories only with meaningful files/content.
- Rust/C++/Redis/microservices/future PostgreSQL DDL remain out of scope until evidence/approval.

A detailed migration map, technology responsibility matrix, service boundaries, risks, and approval checklist are in the companion proposal.

---

## 16. Review checkpoint

### 16.1 Findings requiring a decision

1. Target structure: pragmatic modular monolith with domain apps + integration façades, or the directive's flatter `core/services/apps` target (with compatibility/retained modules)?
2. Scope of service-layer extraction and whether existing view behavior/API contracts must remain byte-for-byte compatible.
3. Permission hardening scope: pending-account access, booking update/delete, profile pk, fleet assignment PATCH, role class alignment.
4. Whether to add integration packages now or first harden permissions/tests and document contracts.
5. Test additions and external verification plan (live Supabase/RLS/providers, load/security) and who owns them.
6. Confirmation that Rust/C++/Redis/microservices/future PostgreSQL DDL remain unimplemented/evidence-gated.
7. Version-control/backup approach given Git CLI unavailability (external archive/backup or installing Git/using another tool).

### 16.2 Expected benefits of the proposed direction

- Clear application integration boundaries without a big-bang rewrite.
- Centralized business rules and reusable services, reducing duplicated logic.
- Stronger authorization/data-integrity controls and regression coverage.
- Accurate documentation and traceability.
- A stable path for future PostgreSQL integration and, only if justified, polyglot/Redis components.

### 16.3 Risks

- Large refactors can disrupt working workflows/tests; mitigate incrementally with compatibility routes and full-suite runs.
- Unmanaged external schema/RLS/grants means structural changes cannot be validated against production.
- No Git CLI/checkpoint limits rollback/branch workflows; use an external backup or restore VCS.
- Scope creep into microservices/polyglot/Redis would add operational cost without measured need; keep them gated.
- Documentation drift persists unless status labels and ownership are enforced.

### 16.4 Current state

- Application code: unchanged for this audit.
- Documentation: this audit and the companion proposal are new; existing reports remain but may be stale.
- Tests: 96 passed, 0 failed after C4; 83 at the Phase A audit baseline.
- No deployment, merge, commit, push, database implementation, or security sign-off.

**Next action:** Present this audit and the target proposal for review. Wait for explicit approval before creating/moving application packages, changing URL/import structure, or extracting services.