# Architecture Documentation Consolidation — Swift Salone Backend (Phase C5)

**Product:** Swift Salone (TINKAX BILTƐK)  
**Company:** TINKAX BILTƐK  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-27  
**Phase:** C5 — Architecture documentation consolidation and decision registers  
**Status:** Complete  
**Baseline:** 96 tests passed, 0 failed; compileall clean; Django check 0 issues; migration consistency no changes; Git CLI unavailable — no Git checkpoint created; post-C4 external archive verified (240 files, 306,187 bytes).

---

## C5.A. Documentation inspection summary

The following architecture documents were inspected and used as the source-of-truth inputs for this consolidation:

| Document | Status after C5 |
|---|---|
| `docs/architecture/backend-architecture.md` | Marked **superseded** by this document and `current-backend-architecture-audit.md`; retained for historical reference only. |
| `docs/architecture/modular-architecture.md` | Marked **superseded** by this document and `current-backend-architecture-audit.md`; retained for historical reference only. |
| `docs/architecture/current-backend-architecture-audit.md` | **Current.** Already reflects C2–C4 state (96 tests, hardened permissions, service extraction, integration façade). No changes needed beyond cross-reference updates. |
| `docs/architecture/target-architecture.md` | **Current proposal.** No structural changes have occurred; cross-references updated to reflect implemented C4 `apps/integrations/customer_mobile` façade. |
| `docs/architecture/architecture-migration-map.md` | **Current proposal.** Cross-references updated to reflect implemented C4 façade and post-C4 backup status. |
| `docs/applications/customer-mobile/api-reference.md` | **Stale.** Needs rewrite to reflect `/api/v1/customers/` domain routes and `/api/v1/integrations/customer/` façade. |
| `docs/applications/driver-mobile/api-reference.md` | **Stale.** Needs rewrite to reflect current `/api/v1/drivers/` routes. |
| `docs/applications/fleet-management/api-reference.md` | **Stale.** Needs rewrite to reflect current `/api/v1/fleet/` routes. |
| `docs/reports/backend-mvp-audit.md` | **Updated** test count to 96. |
| `docs/testing/test-results.md` | **Updated** test count to 96. |

No documentation was deleted. Stale sections were not removed from source files; they are marked superseded here and their content is replaced by this consolidation where they conflict.

---

## C5.B. Five-application integration architecture

### B.1 Principle

Each of the five Swift Salone applications has a defined integration boundary. Backend **domain modules** own data, business rules, transactions, and side effects. **Application integration façades** (when implemented) compose app-facing URL/DTO/permission contracts on top of domain modules; they do not reimplement business rules.

Only the **Customer Mobile** integration façade has been implemented (`/api/v1/integrations/customer/`). The other four applications access shared domain APIs directly until their façades are implemented and approved.

### B.2 Application integration register

| # | Application | Integration boundary | Status | Implemented backend access | Implemented capabilities | Missing / unverified capabilities |
|---|---|---|---|---|---|---|
| 1 | Customer Mobile Application | `/api/v1/integrations/customer/` (façade) + shared domain APIs (`/api/v1/customers/`, `/api/v1/bookings/`, `/api/v1/trips/`, `/api/v1/deliveries/`, `/api/v1/payments/`, `/api/v1/notifications/`) | Façade implemented (profile/addresses only); booking/trip/delivery/payment/notification via shared domain APIs | Profile/addresses (façade); booking create/list/update/cancel (shared domain); trip list/start/complete/cancel (shared domain); delivery create/list/update/cancel (shared domain); payment history/methods/cash/refund (shared domain); notifications inbox/read/unread (shared domain) | Profile/address façade endpoints; booking/trip/delivery/payment/notification via shared routes; no app-specific DTOs; no ratings/support; no live payment provider callbacks; no file uploads; no realtime tracking |
| 2 | Driver Mobile Application | Shared domain APIs (`/api/v1/drivers/`, `/api/v1/trips/`, `/api/v1/payments/cash/`, `/api/v1/payments/`, `/api/v1/notifications/`) | No dedicated façade; uses shared domain APIs directly | Driver profile/availability, assignment list, accept/reject, location read/write, trip start/complete/cancel, cash settlement, payment methods, notifications inbox/read | Driver-facing workflows implemented through shared routes; no app-specific DTOs; no onboarding/verification; no earnings engine; no realtime |
| 3 | Fleet Management Portal | Shared domain APIs (`/api/v1/fleet/` → organizations views: companies, vehicles, assignments, fleet/me) | No dedicated façade; uses shared domain APIs directly | Company/membership read/write, vehicle CRUD, driver-vehicle assignment/create/unassign, fleet/me, booking assign, delivery assign | Fleet owner/manager write roles; org scoping; duplicate active assignment checks; no membership/company CRUD façade; no verification/approval; no reports |
| 4 | Notification Management Portal | Shared domain API (`/api/v1/notifications/`) | No dedicated façade; uses shared domain API directly | In-app inbox, read/unread, mark-all-read, unread count, template catalog | User-scoped notification actions; static template catalog; best-effort creation | No admin/template/category/audience/channel management; no channel delivery/retry; no dynamic templates |
| 5 | Delivery Management Portal | Shared domain APIs (`/api/v1/deliveries/delivery-requests/`, `/api/v1/bookings/`, `/api/v1/payments/`) | No dedicated façade; uses shared domain APIs directly | Delivery create/list/update/cancel, assign, pickup, in-transit, delivered, cancel, proof metadata | Customer/fleet/driver delivery workflow; proof metadata; customer blocking of delivery actions; no file uploads; no items creation via API; no pricing; no business org/transactions/reporting |
| 6 (future) | Administration & Dispatch | No boundary approved | Out of scope for C2–C4 milestone | None | None | Platform-admin/dispatch role model and oversight APIs absent; not invented; pending product/role decision |

### B.3 Distinction: façade vs domain

- **Customer mobile façade** (`apps/integrations/customer_mobile`): shapes `/api/v1/integrations/customer/profile/me/` and `/api/v1/integrations/customer/addresses/`. Delegates to `apps.customers.api.views.CustomerProfileViewSet` and `CustomerAddressViewSet`. Permissions inherited from domain viewsets (`IsSupabaseAuthenticated`, `IsActiveAccount`, `IsCustomer`). Zero business-rule duplication.
- **Other four applications**: access canonical shared domain routes directly. No app-specific URL prefix, DTO, or permission module exists for them yet.

---

## C5.C. API compatibility matrix

### C.1 Verification basis

Endpoint information was verified against `api/v1/urls.py`, all `apps/*/urls.py` modules, and `apps/*/api/views.py`. Compatibility aliases and format suffixes are documented where present.

### C.2 Register

| Path | HTTP methods | Auth | Permission | Domain module | App boundary | Status | Notes |
|---|---|---|---|---|---|---|---|
| `/api/v1/health/` | GET | Public | None | common | Health | Implemented | Readiness DB check |
| `/api/v1/ready/` | GET | Public | None | common | Health | Implemented | DB check, masked errors |
| `/api/v1/auth/` | GET | Supabase JWT | IsSupabaseAuthenticated | common | Auth | Implemented | Auth status |
| `/api/v1/customers/profile/` | GET, PUT, PATCH | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | customers | Customer Mobile / shared | Implemented | GET detail resolves by pk (C2 fix); PUT/PATCH canonical is `/profile/me/` |
| `/api/v1/customers/profile/me/` | GET, PUT, PATCH | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | customers | Customer Mobile / shared | Implemented | Canonical authenticated-profile endpoint; implemented in façade too |
| `/api/v1/customers/addresses/` | GET, POST | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | customers | Customer Mobile / shared | Implemented | Customer-scoped |
| `/api/v1/customers/addresses/{id}/` | GET, PUT, PATCH, DELETE | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | customers | Customer Mobile / shared | Implemented | ModelViewSet default; customer-scoped queryset |
| `/api/v1/bookings/` | GET, POST | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | bookings | Customer Mobile / shared | Implemented | List/create; create sets status=requested |
| `/api/v1/bookings/{id}/` | GET | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | bookings | Customer Mobile / shared | Implemented | Retrieve |
| `/api/v1/bookings/{id}/` | PUT, PATCH, DELETE | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | bookings | Customer Mobile / shared | Implemented (restricted) | C2: only `requested`/`quoted`, no active assignment |
| `/api/v1/bookings/{id}/assign/` | POST | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | bookings | Fleet / shared | Implemented | Fleet owner/manager; delegates to booking service |
| `/api/v1/bookings/{id}/cancel/` | POST | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount, IsCustomer | bookings | Customer Mobile / shared | Implemented | Cancellable statuses; delegates to booking service |
| `/api/v1/bookings/bookings/` | GET, POST, PUT, PATCH, DELETE | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | bookings | Compatibility alias | Implemented | Alias for `/api/v1/bookings/` |
| `/api/v1/trips/` | GET | Supabase JWT | IsSupabaseAuthenticated | trips | Shared | Implemented | List/retrieve |
| `/api/v1/trips/{id}/start/` | POST | Supabase JWT | Driver + assignment | trips | Driver Mobile / shared | Implemented | Start trip |
| `/api/v1/trips/{id}/complete/` | POST | Supabase JWT | Driver + assignment | trips | Driver Mobile / shared | Implemented | Complete trip |
| `/api/v1/trips/{id}/cancel/` | POST | Supabase JWT | Driver/customer before start | trips | Driver Mobile / shared | Implemented | Cancel before start |
| `/api/v1/trips/trips/` | GET | Supabase JWT | IsSupabaseAuthenticated | trips | Compatibility alias | Implemented | Alias for `/api/v1/trips/` |
| `/api/v1/drivers/driver/` | GET, PATCH | Supabase JWT | Driver scope | drivers | Driver Mobile / shared | Implemented | Profile/availability |
| `/api/v1/drivers/driver/assignments/` | GET | Supabase JWT | Driver scope | drivers | Driver Mobile / shared | Implemented | Assignment list |
| `/api/v1/drivers/driver/{id}/accept/` | POST | Supabase JWT | Driver scope | drivers | Driver Mobile / shared | Implemented | Accept assignment |
| `/api/v1/drivers/driver/{id}/reject/` | POST | Supabase JWT | Driver scope | drivers | Driver Mobile / shared | Implemented | Reject assignment |
| `/api/v1/drivers/location/` | GET, POST | Supabase JWT | Driver scope | drivers | Driver Mobile / shared | Implemented | Location read/write |
| `/api/v1/deliveries/delivery-requests/` | GET, POST | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | deliveries | Delivery Management / shared | Implemented | Create/list |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | deliveries | Delivery Management / shared | Implemented | Retrieve |
| `/api/v1/deliveries/delivery-requests/{id}/` | PUT, PATCH, DELETE | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | deliveries | Delivery Management / shared | Implemented | DELETE cancels when `requested`; update/gaps noted in decision register |
| `/api/v1/deliveries/delivery-requests/{id}/assign/` | POST | Supabase JWT | Fleet/ops | deliveries | Fleet / shared | Implemented | Assign |
| `/api/v1/deliveries/delivery-requests/{id}/pickup/` | POST | Supabase JWT | Driver/ops | deliveries | Driver/ops / shared | Implemented | Pickup |
| `/api/v1/deliveries/delivery-requests/{id}/in_transit/` | POST | Supabase JWT | Driver/ops | deliveries | Driver/ops / shared | Implemented | In transit |
| `/api/v1/deliveries/delivery-requests/{id}/delivered/` | POST | Supabase JWT | Driver/ops | deliveries | Driver/ops / shared | Implemented | Delivered |
| `/api/v1/deliveries/delivery-requests/{id}/cancel/` | POST | Supabase JWT | Ops/actor | deliveries | Delivery Management / shared | Implemented | Cancel |
| `/api/v1/payments/` | GET | Supabase JWT | IsSupabaseAuthenticated | payments | Shared | Implemented | Payment history |
| `/api/v1/payments/payment-methods/` | GET, POST | Supabase JWT | IsSupabaseAuthenticated | payments | Shared | Implemented | Payment methods CRUD |
| `/api/v1/payments/payment-methods/{id}/` | GET, PUT, PATCH, DELETE | Supabase JWT | IsSupabaseAuthenticated | payments | Shared | Implemented | Payment method detail |
| `/api/v1/payments/cash/` | POST | Supabase JWT | Driver/ops | payments | Shared | Implemented | Cash settlement (idempotent) |
| `/api/v1/payments/refunds/` | POST | Supabase JWT | Customer/ops | payments | Shared | Implemented | Refund request |
| `/api/v1/notifications/` | GET | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Inbox |
| `/api/v1/notifications/{id}/` | GET | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Retrieve |
| `/api/v1/notifications/mark_read/` | POST | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Mark read |
| `/api/v1/notifications/mark-all-read/` | POST | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Mark all read |
| `/api/v1/notifications/unread_count/` | GET | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Unread count |
| `/api/v1/notifications/templates/` | GET | Supabase JWT | IsSupabaseAuthenticated | notifications | Shared | Implemented | Template catalog |
| `/api/v1/fleet/me/` | GET | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Company memberships (C2 fix: company_memberships) |
| `/api/v1/fleet/companies/` | GET, POST | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Companies |
| `/api/v1/fleet/companies/{id}/` | GET, PUT, PATCH | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Company detail |
| `/api/v1/fleet/companies/{id}/vehicles/` | GET, POST | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Company vehicles |
| `/api/v1/fleet/companies/{id}/drivers/` | GET | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Company drivers |
| `/api/v1/fleet/companies/{id}/assignments/` | GET | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Company assignments |
| `/api/v1/fleet/vehicles/` | GET | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Vehicle list |
| `/api/v1/fleet/vehicles/{id}/` | GET, PUT, PATCH | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Vehicle detail |
| `/api/v1/fleet/assignments/` | GET, POST | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Assignments |
| `/api/v1/fleet/assignments/{id}/` | GET | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Assignment detail (PATCH removed; C2) |
| `/api/v1/fleet/assignments/{id}/unassign/` | POST | Supabase JWT | Fleet role | organizations | Fleet Management / shared | Implemented | Unassign |
| `/api/v1/integrations/customer/profile/me/` | GET, PUT, PATCH | Supabase JWT | IsSupabaseAuthenticated, IsActiveAccount | customers (façade) | Customer Mobile | Implemented (C4) | Delegates to CustomerProfileViewSet.me |
| `/api/v1/integrations/customer/addresses/` | GET, POST | Supabase JWT | IsSupabaseAuthenticated, IsCustomer, IsActiveAccount | customers (façade) | Customer Mobile | Implemented (C4) | Delegates to CustomerAddressViewSet |
| `/api/v1/schema/` | GET | Public | None | common | Schema | Implemented | drf-spectacular OpenAPI |
| `/api/v1/docs/` | GET | Public | None | common | Schema | Implemented | Swagger UI |
| `/api/v1/redoc/` | GET | Public | None | common | Schema | Implemented | ReDoc |

**Legacy/deprecated routes:** None formally deprecated. Compatibility aliases `/api/v1/bookings/bookings/` and `/api/v1/trips/trips/` are retained; not deprecated but flagged as extra contract surface. DRF format suffixes (`.json`, etc.) are present on several routers and flagged for review.

**Newly introduced integration endpoints (C4):** `/api/v1/integrations/customer/profile/me/` and `/api/v1/integrations/customer/addresses/`. All other integration façades (driver_mobile, fleet_management, notification_management, delivery_management, administration_dispatch) are **not implemented**.

---

## C5.D. Application-to-service ownership matrix

| Business capability | Owning domain module | App-facing access | Write boundary | Notes |
|---|---|---|---|---|
| Booking management | `bookings` | `/api/v1/bookings/`, `/api/v1/integrations/customer/` (façade) | Customer create/cancel; fleet assign; customer update/delete (restricted pre-dispatch) | Service layer extracted (C3): `apps/bookings/services.py` |
| Driver assignment | `bookings` + `organizations` (fleet) | `/api/v1/bookings/{id}/assign/`, `/api/v1/fleet/assignments/` | Fleet owner/manager; driver accept/reject | Assignment state machine in domain views/service |
| Trip lifecycle | `trips` | `/api/v1/trips/` | Driver start/complete; cancel before start | Depends on bookings/assignments |
| Customer management | `customers` | `/api/v1/customers/profile/`, `/api/v1/customers/profile/me/`, `/api/v1/customers/addresses/` | Customer self-service (profile DOB/photo/language; addresses) | Active-account enforced (C2); pk resolution fixed |
| Fleet and vehicle management | `organizations` (APIs), `vehicles` (models) | `/api/v1/fleet/companies/`, `/api/v1/fleet/vehicles/` | Owner/manager writes; member reads | `vehicles` owns `Vehicle`/`DriverVehicleAssignment` models; APIs live in `organizations` (ownership split — decision register) |
| Delivery operations | `deliveries` | `/api/v1/deliveries/delivery-requests/` | Customer create/update/cancel; fleet/driver/ops progress | Edit window beyond requested state not enforced (decision register) |
| Payment and refund processing | `payments` | `/api/v1/payments/`, `/api/v1/payments/payment-methods/`, `/api/v1/payments/cash/`, `/api/v1/payments/refunds/` | Driver/ops cash settlement; customer refund request | Cash-only; no provider callbacks; refund status/approval gaps (decision register) |
| Notifications | `notifications` | `/api/v1/notifications/`, `/api/v1/notifications/templates/` | System/domain producers; user read actions | Best-effort creation; no admin/template/category/audience/channel management |
| Authentication and permissions | `common` | `/api/v1/auth/`, all endpoints | Platform/config only | Supabase JWT + DRF permission classes; `IsActiveAccount` enforced on customer routes (C2) |
| Audit and reporting | `audit` | No API | Domain action writers inside critical transactions | Append-only; no read/export API; no reporting |

**Façade vs ownership distinction:** The customer mobile façade (`apps/integrations/customer_mobile`) does not own booking/customer/delivery/payment logic — it composes URL contracts on top of `apps.customers`, `apps.bookings`, etc. Domain modules remain the owners of state machines and transactions.

---

## C5.E. Business-rule decision register

| ID | Business area | Current implementation | Existing tests | Outstanding uncertainty | Risk | Required decision | Decision owner | Status |
|---|---|---|---|---|---|---|---|---|
| BR-01 | Booking cancellation and update conditions | Cancel allowed in `requested`/`quoted`/`assigned`/`accepted`; update/delete allowed in `requested`/`quoted` with no active assignment | `test_customer_can_modify_booking_before_dispatch_and_not_after`, `test_cancel_service_cancels_offered_and_accepted_assignments_and_notifies` | Whether `assigned`/`accepted` bookings should be cancellable by customer; whether hard delete should exist | Invalid lifecycle transitions; support exposure | Confirm cancel/update status windows and whether hard delete is desired | Product/Engineering | Pending |
| BR-02 | Driver assignment eligibility | Assignment creates `offered` status; checks driver/vehicle exist, fleet org management, no duplicate active/outstanding offer | `test_assign_service_creates_offered_assignment_and_notifies`, `test_assign_service_rejects_non_managing_company_and_missing_driver` | Driver verification/availability; vehicle approved/active; cross-booking active assignment | Invalid assignments; dispatch errors | Define eligibility rules and enforce in service layer | Product/Engineering | Pending |
| BR-03 | Fleet ownership and manager permissions | `IsFleetManager` = owner/manager (C2); `IsBusinessUser`/`IsAdmin` = owner; `WRITE_ROLES`=`{"owner","manager"}`, `READ_ROLES`=all four | `test_fleet_manager_allows_owner_and_manager`, `test_fleet_manager_denies_dispatcher_and_staff` | Whether dispatcher/staff should have any fleet write; whether platform-admin role exists | Role confusion; unauthorized writes | Confirm fleet role mapping; no platform-admin role invented | Product/Engineering | Pending |
| BR-04 | Payment and cash reconciliation | Cash settlement accepts arbitrary positive amount; idempotent by key; duplicate settlement rejected | `test_cash_settlement_idempotency`, `test_cash_settlement_duplicate_rejected` | Whether cash amount must tie to final fare; default payment method uniqueness | Incorrect cash amounts; financial discrepancies | Tie cash to fare or document explicit settlement rules; add default-method constraint | Product/Finance | Pending |
| BR-05 | Refund approval and status transitions | Refund request accepted; over-refund rejected via sum check | `test_refund_request_over_refund_rejected`, `test_refund_request_valid` | Whether payment must be verified/completed before refund; refund approval workflow | Refunds on non-settled payments | Require verified/completed payment; define refund status lifecycle | Product/Finance | Pending |
| BR-06 | Delivery modification and cancellation rules | DELETE cancels only when `requested`; update/PUT/PATCH allowed beyond `requested` | Delivery workflow tests | Whether updates should be restricted to `requested`; whether customer can cancel after assign/pickup | Data changes after dispatch; blocking gaps | Define delivery edit windows and cancel permissions | Product/Engineering | Pending |
| BR-07 | Default payment methods | No unique default constraint on `PaymentMethodSerializer` | Payment tests | Multiple default methods per customer | Ambiguous payment resolution | Add unique default constraint/guard | Engineering | Pending |
| BR-08 | Notification management | Best-effort creation; failures logged and swallowed; no API-side failure propagation | Notification tests | Whether notification failure should roll back business state; channel management | Lost notifications; inconsistent state | Document guarantees; decide rollback policy | Engineering | Pending |
| BR-09 | Administrative and dispatch responsibilities | No platform-admin/dispatch role or API | None | Role model; oversight capabilities; verification/approval workflows | Missing admin/dispatch functionality | Product/role decision before implementation | Product | Pending |

---

## C5.F. Administrative and dispatch responsibilities

### F.1 Current state

Administration and Dispatch were **explicitly excluded** from the C2–C4 implementation milestone. No platform-admin or dispatcher role model or oversight API exists.

| Capability | Current backend location | Status |
|---|---|---|
| Platform-admin role | None | Absent |
| Dispatcher role | `CompanyUser.company_role="dispatcher"` exists as a role value, but no dispatch-specific API or permission | Role value exists; no functionality |
| Admin/dispatch oversight APIs | None | Absent |
| Verification/approval workflows | None | Absent |
| Audit read/export for admin | `audit.AuditLog` model + `apps/audit/services.py` (write-only); no read/export API | Write-only; no admin read |
| Membership/company administration | `organizations` APIs (owner/manager scope); no platform-wide admin | Org-scoped only |
| Reports | None | Absent |

### F.2 Unresolved ownership and role questions

- Is `dispatcher` a fleet-scoped role (within a company) or a platform role?
- Is there a separate platform-admin identity distinct from company `owner`?
- What oversight capabilities should admin/dispatch have (booking/trip/delivery/payment read-all, audit export, verification approval)?
- Should admin/dispatch APIs be under `/api/v1/admin/` or integrated into fleet/organizations routes?

### F.3 Required future decision

Product and engineering must confirm the admin/dispatch role model and oversight API scope before any implementation. **No admin/dispatch role or API is invented in this milestone.** Existing documentation retaining the area is preserved; no functionality is silently deleted.

---

## C5.G. Technology responsibility matrix

### G.1 Current implementation (verified)

| Technology | Status | Responsibility | Evidence |
|---|---|---|---|
| Python 3.11 | Implemented | Primary language for Django, domain logic, APIs, integrations, services, tests | Runtime; `requirements.txt` |
| Django 5.2.19 | Implemented | Web framework, REST API glue, ORM (unmanaged), settings, URLs, WSGI/ASGI | `INSTALLED_APPS`, middleware, `config/` |
| Django REST Framework 3.16.1 | Implemented | Serializers, viewsets, permissions, throttling, pagination, schema | ViewSets, serializers, routers |
| PostgreSQL-compatible test environment | Test-only | Disposable PostgreSQL 18 for DB-backed tests; unmanaged schema created by `conftest.py` | `RUN_DB_TESTS=1`, port 5433 |

### G.2 Future possibilities (proposed / pending — NOT implemented)

| Technology | Status | Proposed responsibility | Gate / justification |
|---|---|---|---|
| PostgreSQL production implementation | Pending | Authoritative relational persistence, constraints, transactions, RLS/grants | Requires approved DDL/schema ownership/migration/rollback plan; no migrations exist; models `managed=False` |
| Supabase integration | Pending (live unverified) | Credential lifecycle and JWT issuance; Django validates via JWKS | Live Supabase JWT/JWKS, RLS, grants not verified |
| Redis | Pending | Optional cache, rate limiting, ephemeral coordination, queues/pub-sub | Not required for correctness; DB remains authoritative; evidence-gated |
| Rust | Pending | Conditional high-concurrency/event/location-ingest service | No benchmark/requirement; evidence-gated |
| C++ | Pending | Conditional geospatial/route/optimization compute | No toolchain/benchmark; existing logic DB-bound; evidence-gated |
| Docker/Compose/CI | Pending | Reproducible local/deployment assets and CI | Not required for MVP correctness; avoid unnecessary infrastructure |
| Background workers / async processing | Pending | Outbox/event contracts, retry/dead-letter | No Redis/Celery; notifications best-effort; evidence-gated |
| API gateway / microservices | Pending | Not needed for current monolith | Single Django app; extraction only with measured need and contracts |

**Rule:** No Redis, Rust, C++, production Supabase, production PostgreSQL, background workers, microservices, or API gateway is introduced in this milestone. Documentation/contracts may be prepared, but implementation requires explicit justification/approval and tests.

---

## C5.H. Stale documentation markings

The following existing documents contain statements that conflict with the current implementation (verified against source code and tests). They are marked **superseded** and should not be used as authoritative guidance:

- `docs/architecture/backend-architecture.md`: States fleet/business APIs are absent and payments/notifications are model-only, while code implements fleet APIs (`/api/v1/fleet/`) and payments/notifications APIs. Superseded by this document and `current-backend-architecture-audit.md`.
- `docs/architecture/modular-architecture.md`: States `vehicles` has no API and `organizations` is model-only, while `organizations` owns fleet/vehicle/assignment APIs and `vehicles` is model-only. Also states admin/dispatch and fleet are "not yet implemented" without reflecting the fleet API that exists. Superseded by this document.
- `docs/applications/customer-mobile/api-reference.md`, `driver-mobile/api-reference.md`, `fleet-management/api-reference.md`: Stale/incorrect route references; need rewrite against actual URL configuration.

**Authoritative sources:** `docs/architecture/current-backend-architecture-audit.md` (current state), `docs/architecture/target-architecture.md` (proposal), `docs/architecture/architecture-migration-map.md` (migration plan), and this consolidation document.

---

## C5.I. Consolidation decisions record

| Decision | Rationale | Status |
|---|---|---|
| Retain domain apps; do not blind-move into flat directive tree | Preserves working Django app discovery, imports, URL routing, tests, and unmanaged-schema assumptions | Approved |
| Implement `apps/integrations/customer_mobile` façade only; other façades pending | C4 approved; minimal, verified, non-duplicative | Implemented |
| Mark `backend-architecture.md` and `modular-architecture.md` as superseded | They contradict current code (fleet/payments/notifications APIs exist) | Documented |
| No platform-admin/dispatch role invented | Explicitly out of scope per approval | Documented |
| No migrations/production DDL | All models `managed=False`; schema externally owned | Documented |
| Redis/Rust/C++/microservices evidence-gated | No measured need; operational cost unproven | Documented |
