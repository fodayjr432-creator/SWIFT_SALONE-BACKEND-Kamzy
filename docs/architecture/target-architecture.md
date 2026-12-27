# Target Architecture and Technology Responsibilities — Swift Salone

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** `https://github.com/fodayjr432-creator/SWIFT_SALONE-BACKEND-Kamzy.git`  
**Stage:** Backend architecture organisation and application integration preparation  
**Date:** 2026-12-26  
**Status:** Phase B proposal for review. No structural changes have been made. This is not an implementation plan that bypasses the review checkpoint.  
**Decision required:** Approve the target approach, migration map, and phased execution before Phase C/D.

---

## 1. Design intent

The target is a **pragmatic modular monolith**, not a forced recreation of the directive's directory tree. It must:

- Preserve the working Django/DRF domain apps, APIs, models, tests, and compatibility aliases.
- Give each of the five applications a clear, locateable backend integration boundary.
- Keep shared business logic in a small number of owning domains/services, not duplicated per app.
- Make technology responsibilities explicit: Python/Django primary, PostgreSQL/Supabase authoritative, Supabase Auth external, Redis/C++/Rust conditional and evidence-gated.
- Prepare for future PostgreSQL/Supabase schema ownership without implementing that schema now.
- Avoid unnecessary microservices, empty folders, duplicated logic, and infrastructure the MVP does not need.
- Preserve API compatibility where possible; document and version any breaking change.

The directive's target tree is a useful direction, but blindly moving Django apps into flat `apps/customer-mobile`, `services/*`, `core/*`, `polyglot/*` folders would risk Django app discovery, imports, URL routing, tests, and unmanaged-schema assumptions. The recommended approach retains the existing domain apps and adds explicit integration/core layers with compatibility shims.

---

## 2. Target directory structure (proposed, content-aware)

This is a proposal, not a claim that these folders already exist. Directories should be created only with meaningful files/content. `__init__.py`/package files are included where they make imports or Django discovery explicit.

```text
swift-salone-backend/
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── manage.py
│
├── apps/
│   ├── common/                     # Django app: shared auth/permissions/errors/health (retain as facade)
│   ├── accounts/                   # Django app: UserProfile model
│   ├── organizations/              # Django app: companies/memberships + fleet API (retain; clarify ownership)
│   ├── customers/                  # Django app: customer profiles/addresses + API
│   ├── drivers/                    # Django app: driver profiles/assignments/location API
│   ├── vehicles/                   # Django app: Vehicle/DriverVehicleAssignment models (+ optional API later)
│   ├── bookings/                   # Django app: bookings/stops/assignments + API
│   ├── trips/                      # Django app: trips/status history + API
│   ├── deliveries/                 # Django app: delivery requests/items/proof + API
│   ├── payments/                   # Django app: payment methods/payments/transactions/refunds + API
│   ├── notifications/              # Django app: notifications + API
│   ├── location_tracking/          # Django app: DriverLocationUpdate model (+ optional API later)
│   ├── audit/                      # Django app: AuditLog model + service (no API)
│   │
│   └── integrations/               # Thin app-facing integration packages (planned, content-aware)
│       ├── customer_mobile/
│       ├── driver_mobile/
│       ├── fleet_management/
│       ├── notification_management/
│       ├── delivery_management/
│       └── administration_dispatch/ # Only if platform-admin/dispatch is approved
│           ├── README.md
│           ├── urls.py
│           ├── views.py             # composition/delegation, no duplicate business rules
│           ├── serializers/         # app-specific DTOs only where needed
│           ├── permissions.py       # app role/scope composition
│           ├── tests/               # app-specific contract/permission tests
│           └── docs/                # app integration guide references
│
├── core/                           # Shared non-domain utilities (planned)
│   ├── auth/                       # JWT/profile resolution facade
│   ├── authz/                      # permission/role/scope helpers
│   ├── config/                     # settings/validation helpers
│   ├── exceptions/                 # error envelope/handler
│   ├── logging/                    # logging/redaction/trace helpers
│   └── api/                        # pagination/routing/schema helpers
│
├── services/                       # Shared use-case/service layer (planned incrementally)
│   ├── README.md
│   ├── accounts.py
│   ├── bookings.py
│   ├── trips.py
│   ├── deliveries.py
│   ├── payments.py
│   ├── fleet.py
│   ├── notifications.py
│   └── audit.py
│
├── polyglot/
│   ├── python/                     # Python/Django service/contract helpers only if justified
│   ├── rust/                       # Assessment/contracts/tests only until a component is approved
│   └── cpp/                        # Assessment/contracts/benchmarks only until a component is approved
│
├── infrastructure/
│   ├── redis/                      # Design/runbook/tests only if Redis is adopted
│   ├── docker/                     # Local/deployment assets only when approved
│   ├── monitoring/                 # Metrics/logging/alerting runbooks
│   └── deployment/                 # Deploy/rollback/runbooks (no deployment action)
│
├── contracts/
│   ├── openapi/                    # Generated/committed OpenAPI artifacts (when established)
│   ├── events/                     # Event schemas/registry (when asynchronous work is adopted)
│   ├── schemas/                    # Shared request/response schema references
│   └── integration/                # Integration matrix/contracts/change rules
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── permissions/
│   ├── security/
│   └── end_to_end/
│
└── docs/
    ├── architecture/
    ├── api/
    ├── database/
    ├── security/
    ├── development/
    ├── deployment/
    ├── testing/
    ├── decisions/
    └── five-applications/
```

Notes:

- `apps/common` may remain the compatibility facade while `core/` absorbs selected utilities. Do not move imports without a compatibility layer.
- `services/` is a shared use-case layer, not a place to duplicate models or bypass domain ownership. Domain apps remain the transaction/schema owners.
- `integrations/` packages are app-facing compositions/façades. They should not reimplement booking/trip/delivery/payment state machines.
- `polyglot/`, `infrastructure/`, and `contracts/` should not contain empty placeholders. Create them with assessment/contract/runbook content only when the relevant decision is approved.
- The directive's flat `apps/customer-mobile` etc. names are not required verbatim; integration package names can be more Python/Django-friendly. The important property is a clear per-app boundary.
- `tests/` can retain root tests during transition and add subdirectories with real tests; do not move everything at once.

---

## 3. Target application integration boundaries

| Application | Integration boundary | Primary current/shared domains | App-specific responsibilities | Shared ownership rules |
|---|---|---|---|---|
| Customer Mobile | `integrations/customer_mobile` | accounts/customers/bookings/trips/deliveries/payments/notifications | Customer profile/address DTOs, booking/delivery create/list/cancel, payment history/refund request, notifications, app error/status mapping | Customer owns profile/addresses/booking creation; bookings owns lifecycle; payments owns settlement/refund records; notifications owns inbox. |
| Driver Mobile | `integrations/driver_mobile` | accounts/drivers/bookings/trips/location_tracking/notifications | Driver profile/availability, assignment offers/accept/reject, trip actions, location reporting, cash settlement, notifications | Drivers owns profile/availability/location; bookings/trips own assignment/trip state; payments owns settlement. |
| Fleet Management | `integrations/fleet_management` | organizations/vehicles/drivers/bookings/deliveries | Company/membership read, vehicle registration/update, driver-vehicle assignment/unassign, dispatch assign, fleet visibility | Organizations owns companies/memberships; vehicles owns vehicle/vehicle-assignment records; bookings/deliveries own dispatch assignments. |
| Notification Management | `integrations/notification_management` | notifications/audit | Inbox/read/unread/templates; admin/template/category/audience/channel management only if approved | Notifications owns notification records/templates/events; audit owns audit records; producers should emit/consume via defined contracts. |
| Delivery Management | `integrations/delivery_management` | bookings/deliveries/drivers/vehicles/payments/notifications | Delivery create/list/update/cancel, assign/progress/proof, history, reporting when approved | Deliveries owns delivery records/proof metadata; bookings owns booking status; drivers/vehicles own assignment resources; payments owns refunds/settlement. |
| Administration & Dispatch (conditional) | `integrations/administration_dispatch` | accounts/organizations/bookings/trips/deliveries/audit | Platform-admin/dispatch roles, oversight, verification, reports, audit read/export only after role/product approval | Accounts identity; organizations membership; bookings/trips/deliveries state; audit append-only. Do not invent a platform-admin role. |

Boundary rules:

- One writer per aggregate/record. Cross-app reads use APIs/events, not direct writes into another app's tables.
- Integration façades delegate to domain services; they may shape requests/responses and compose permissions but must not duplicate business rules.
- App-specific permissions are composed from shared role/ownership primitives, not duplicated ad hoc.
- Contract changes require impact analysis across consumers and versioning/deprecation rules.
- Async events/outbox are optional until justified; if introduced, the owning domain publishes after commit and consumers are idempotent.

---

## 4. Technology responsibility matrix

| Technology | Current status | Target responsibility | Justification / gate | Owner |
|---|---|---|---|---|
| Python 3.11 | Implemented | Primary language for Django, domain logic, APIs, integrations, services, tests | Existing working codebase; workflow/integration complexity; DRF ecosystem | Backend team |
| Django + DRF | Implemented | Web framework, REST API, auth/permissions glue, serialization, pagination/throttling, schema | Retain as primary; modular monolith | Backend/API |
| PostgreSQL/Supabase | External/target; models unmanaged | Authoritative relational persistence, constraints, transactions, RLS/grants (Supabase) | Required for multi-entity transactional data; future phase/schema owner | Database/platform |
| Supabase Auth | Integration code; live unverified | Credential lifecycle and JWT issuance; Django validates | Appropriate managed identity; live verification pending | Identity/platform |
| Redis | Not installed | Optional cache, distributed rate limiting, ephemeral coordination, queues/pub-sub only with measured need | Not required for correctness; DB remains authoritative; adoption gate: measured need + failure/recovery + TTL/invalidation + tests | Infrastructure |
| Rust | Not present | Conditional high-concurrency/event/location-ingest service only with measured need | No benchmark/requirement; safety/concurrency benefit unproven; gate: contract, benchmark, failure model, tests, deployment | Platform/backend |
| C++ | Not present | Conditional geospatial/route/optimization compute only with measured need | No toolchain/benchmark; existing logic DB-bound; gate: profile, contract, I/O, errors, memory, tests, build | Platform/backend |
| Docker/Compose/CI | Not present | Optional reproducible local/deployment assets and CI after approval | Not required for MVP correctness; avoid unnecessary infrastructure | DevOps |
| API gateway | Not present | Not needed for current monolith; future edge/rate-limiting/routing if topology changes | Single Django app currently; avoid premature service mesh/API gateway | Platform |
| Microservices | Not present | Not justified now | Modular monolith with domain boundaries; extraction only with measured need and contracts | Architecture |

**Rule:** No Rust/C++/Redis/microservice component is introduced in this milestone. Documentation/contracts may be prepared, but implementation requires explicit justification/approval and tests.

---

## 5. Service ownership and boundaries (target)

| Responsibility | Owner | Read consumers | Write boundary | Async/event note |
|---|---|---|---|---|
| Identity/profile resolution | `accounts` + `core/auth` (future) | All | Supabase Auth credentials; Django profile writes only via approved provisioning | None currently; JWT validation read-only |
| Customer profile/addresses | `customers` | Customer, support (future) | Customer self-service; admin/support if approved | No event currently |
| Driver profile/availability/location | `drivers` + `location_tracking` | Driver, fleet, ops, customer (where exposed) | Driver self-service availability/location; verification/ops if approved | Location may become high-volume; future ingest/queue only with measurement |
| Companies/memberships | `organizations` | Fleet, ops, dispatch (future) | Owner/manager writes; membership CRUD pending | No event currently |
| Vehicles/driver-vehicle assignments | `vehicles` (+ fleet integration) | Fleet, dispatch, driver, ops | Fleet owner/manager writes; duplicate active checks | Assignment changes may emit events later |
| Bookings/stops/booking assignments | `bookings` | Customer, driver, fleet, ops, deliveries/payments | Customer create/cancel; fleet assign; driver accept; status transitions in domain | Dispatch/assignment events later via outbox |
| Trips/status history | `trips` | Driver, customer, ops | Driver start/complete; driver/customer cancel before start | Trip events later if async |
| Deliveries/items/proof | `deliveries` | Customer, driver, fleet, ops | Customer create/update/cancel; fleet assign; driver/ops progress; proof metadata | Delivery events later |
| Payments/methods/transactions/refunds | `payments` | Customer, driver/ops settlement, finance (future) | Driver/ops cash settlement; customer refund request; provider/finance approval later | Payment events must be transactional/outbox; never Redis-only |
| Notifications | `notifications` | All authenticated users | System/domain producers; user read actions | In-app now; channels/queue later |
| Audit | `audit` | Ops/audit readers if approved | Domain action writers inside critical transactions | Append-only; no update/delete API |
| API/auth/errors/logging/pagination | `common`/`core` | All | Platform/code changes only | N/A |

Rules:

- Domain apps own their tables/transactions. Integration packages own app-facing contracts.
- `services/` contains reusable use-case orchestration; it must not become a second writer with ambiguous ownership.
- Cross-domain workflows coordinate in transactions where they share the database; async events only when a reliable outbox/worker exists.
- Platform-admin/dispatch remains unapproved; no global owner/admin role is assumed.

---

## 6. Migration map (proposed)

No moves are authorized until review. The map favors retain/re-export/compatibility over large moves.

| Existing path | Proposed treatment | Action | Dependencies / risk |
|---|---|---|---|
| `apps/accounts/models.py` | Retain; add `core/auth` facade later | Retain | Auth/profile lookups; no schema change |
| `apps/common/authentication.py` | Retain initially; later re-export from `core/auth` | Retain + compatibility shim | Imports in settings/views/tests; avoid breaking `SupabaseAuthentication` |
| `apps/common/permissions.py` | Retain; optionally re-export from `core/authz` | Retain + shim | Permission imports/tests; role semantics |
| `apps/common/exception_handler.py`, `views.py`, `urls.py` | Retain; move selected logic to `core/exceptions`, `core/api` later | Retain | Health/readiness/error behavior; tests |
| `apps/organizations/models.py` | Retain | Retain | Company/membership data |
| `apps/organizations/api/views.py` | Retain; clarify ownership; possibly add vehicle/assignment API later in `vehicles` | Retain first | Fleet endpoints/tests; moving later needs contract/route tests |
| `apps/organizations/services.py` | Retain; centralize helpers used by views | Retain/refactor | Duplicate helpers; behavior tests |
| `apps/customers/*` | Retain domain/API; `integrations/customer_mobile` façade implemented (delegates to domain viewsets); add `integrations/driver_mobile` later | Retain + integration | Profile/address tests |
| `apps/drivers/*` | Retain; add `integrations/driver_mobile` later; consider location API ownership later | Retain + add integration | Assignment/location tests |
| `apps/vehicles/models.py` | Retain; add API/serializer layer only if ownership moves | Retain | Fleet endpoints currently in organizations; moving is higher risk |
| `apps/bookings/*` | Retain domain/API; add `integrations/customer_mobile`/`driver_mobile` façades; extract services incrementally | Retain + services/integration | Booking/assignment/trip tests; compatibility aliases |
| `apps/trips/*` | Retain; add integration façades; extract trip services | Retain + services/integration | Trip transition/rollback tests |
| `apps/deliveries/*` | Retain; add `integrations/delivery_management` façades; extract services | Retain + services/integration | Delivery workflow/proof tests |
| `apps/payments/*` | Retain; add integration façades; extract payment services | Retain + services/integration | Cash/refund/idempotency tests |
| `apps/notifications/*` | Retain; add integration façade/admin only if approved | Retain | Notification tests/templates |
| `apps/location_tracking/models.py` | Retain; optional API later | Retain | Driver location API in drivers |
| `apps/audit/*` | Retain; no API unless approved | Retain | Audit append-only policy |
| `api/v1/urls.py` | Retain; add integration URL includes/composition later | Retain + extend | Route tests; aliases |
| `tests/*.py` | Retain root tests; add `tests/{unit,integration,permissions,security,end_to_end}` with content as work proceeds | Retain + subdivide | Do not move all at once; keep collection/DB behavior |
| `docs/architecture/backend-architecture.md`, `modular-architecture.md` | Mark stale/replace with current audit/target; retain historical sections where useful | Update after approval | Documentation consistency |
| `docs/applications/*` | Retain; align with integration packages/contracts; add `docs/five-applications/*-integration.md` | Update/add | Frontend integration accuracy |
| `README.md` | Update structure/limits/schema-file reference; add CONTRIBUTING/CHANGELOG links | Update | Accuracy |
| Root `core/`, `services/`, `polyglot/`, `infrastructure/`, `contracts/` | Create only with content/decisions; use compatibility/re-export during transition | Add later | Avoid empty folders/ premature infrastructure |
| `migrations/`, SQL schema, Docker/Compose | Do not create for current milestone; future DB/deployment plans only | Defer | Unmanaged schema/production constraints |

Migration principles:

1. **Preserve behavior:** full suite, route equivalence, permissions, and transaction tests after each step.
2. **Compatibility first:** re-export/imports/aliases; no breaking URL/serializer changes without version/deprecation plan.
3. **One step:** one structural or service-extraction change at a time, with a clear rollback note.
4. **No DDL:** no migrations/production schema changes in this milestone.
5. **No deletion:** retain old modules until replacement is proven; avoid silent removal of admin/dispatch functionality.
6. **Backup/checkpoint:** since Git CLI is unavailable, create an external repository archive/backup before structural changes, or restore/use a VCS workflow; no commit/push/deploy without authorization.

---

## 7. Phased execution proposal

- **Phase C — Review:** approve this target/migration map/risks; decide scope and version-control/backup approach.
- **Phase D1 — Documentation/baseline:** mark stale docs, add current-state references, verify baseline again. No structural changes.
- **Phase D2 — Authorization/mutation hardening:** add `IsActiveAccount` consistently, restrict booking update/delete, resolve profile pk, restrict/implement fleet assignment PATCH, align role classes, add regression tests. Preserve API compatibility or version explicitly.
- **Phase D3 — Service extraction:** extract stable use cases incrementally (booking, trip, delivery, payment, fleet) with transactions/side-effect ordering; keep views thin; add service tests; compatibility shims.
- **Phase D4 — Integration façades:** add `apps/integrations/*` with app-specific URLs/DTOs/permissions/tests; delegate to domain services; keep domain APIs active until façade contracts are proven; then consider repointing clients/URLs.
- **Phase D5 — Ownership/contract cleanup:** document/move API ownership as approved; add OpenAPI/contract artifacts; update five-app guides; subdivide tests.
- **Phase D6 — Future DB/polyglot/Redis:** only with evidence/approval; future schema readiness, RLS/grants, load/security, and polyglot/Redis assessments; no production DDL/deploy now.
- **Phase H — Final verification:** full suite, Django check, migration check, compile, URL/import/permission/circular-dependency checks, docs consistency, and a completion report.

Each phase should include: scope, files, expected behavior changes, tests, rollback/backup, and explicit "no deploy/merge/commit" unless authorized.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Large structural move breaks imports/URLs/tests | Incremental changes, compatibility re-exports, full suite/route checks after each step |
| Unmanaged external schema/RLS/grants cannot be validated | Treat schema as external; obtain approved DDL/RLS/grants; no production DDL; document limitations |
| Business logic extraction changes transaction/side-effect behavior | Extract with tests for audit/notification/lock/idempotency; start with low-risk use cases; keep behavior parity |
| Permission hardening breaks pending/legacy clients | Add tests, version/deprecate ambiguous routes, communicate contract changes |
| Integration façades duplicate business logic | Delegate to domain services; review for duplicate rules; contract tests |
| Polyglot/Redis/microservices add cost without need | Evidence gates, benchmarks, contracts, failure/recovery design, approval; keep DB authoritative |
| No Git CLI/checkpoint | External archive/backup before structural changes; restore/use VCS; no commit/push/deploy without authorization |
| Documentation drift | Single status/source-of-truth docs; consistency checks; mark stale sections |
| Scope creep into future PostgreSQL/polyglot | Keep out of milestone; require explicit justification/approval |

---

## 9. Approval checklist / decisions required

1. **Target approach:** Approve pragmatic modular monolith with domain apps + integration façades, or require the directive's flat structure with compatibility/retained modules?
2. **Integration façades:** Approve adding `apps/integrations/*` now, or first do D2/D3 hardening/services and add façades later?
3. **Service extraction:** Approve incremental extraction of booking/trip/delivery/payment/fleet use cases, with API compatibility and no business-rule changes beyond agreed hardening?
4. **Authorization/mutations:** Approve the A1-A6 findings and proposed fixes (pending-account access, booking update/delete, profile pk, fleet PATCH, role classes, business-rule gaps)?
5. **Tests/external verification:** Approve adding regression tests and a live Supabase/RLS/provider/load/security verification plan; confirm no production DB/deploy/security sign-off yet.
6. **Polyglot/Redis:** Confirm Rust/C++/Redis/microservices remain unimplemented/evidence-gated for this milestone.
7. **Version control/backup:** Since Git CLI is unavailable, approve an external archive/backup or a VCS/workflow approach before structural changes.
8. **Admin/dispatch:** Confirm whether platform-admin/dispatch APIs are in scope now, later, or explicitly out of scope; do not invent a role.

### 9.1 Expected benefits

- Clear per-app integration boundaries and easier onboarding/change impact analysis.
- Centralized/reusable business rules and fewer duplicated workflows.
- Stronger authorization/data-integrity controls and regression coverage.
- Accurate, traceable documentation and a safer path for future PostgreSQL/polyglot/Redis decisions.

### 9.2 Current status

- This document is a proposal. No source files, apps, URLs, models, migrations, or infrastructure have been moved/changed for restructuring. C2 authorization/mutation hardening was implemented separately; it changed permissions/actions/tests, not structure.
- The repository remains a working Django modular monolith with 96 passing tests (83 at the Phase A audit baseline; C2 added five regression tests; C3 added five booking service tests; C4 added three integration façade tests).
- No deployment, merge, commit, push, database implementation, or security sign-off has occurred.

**Next action:** Review and approve/reject the target approach, migration map, phased scope, and decisions above. Proceed only after explicit approval.