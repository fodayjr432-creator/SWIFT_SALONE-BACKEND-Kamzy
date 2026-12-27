# Architecture Migration Map — Swift Salone

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** `https://github.com/fodayjr432-creator/SWIFT_SALONE-BACKEND-Kamzy.git`  
**Date:** 2026-12-26  
**Status:** Proposed map for review. No files have been moved, renamed, or restructured. No commit/merge/deploy/DB change has occurred.  
**Decision required:** Approval of this map and the phased execution before Phase C/D.

---

## 1. Purpose and constraints

This map translates the current repository into the proposed target architecture without a big-bang rewrite. It is constrained by:

- Existing Django app discovery, imports, settings, URL routing, and tests must remain working.
- All domain models are `managed=False`; the schema is externally owned. No migrations or production DDL are part of this milestone.
- Existing API compatibility should be preserved where possible; breaking changes need a version/deprecation plan and approval.
- No deletion of existing functionality, especially administration/dispatch documentation/behavior.
- No microservices/Rust/C++/Redis/future PostgreSQL DDL unless explicitly justified and approved.
- Git CLI is unavailable, so recoverable checkpoints require an external archive/backup or another VCS workflow. No commit/push/deploy without authorization.

---

## 2. Current-to-target principles

1. **Retain working domain apps.** Keep `apps/accounts`, `organizations`, `customers`, `drivers`, `vehicles`, `bookings`, `trips`, `deliveries`, `payments`, `notifications`, `location_tracking`, `audit`, and `common` as Django domain modules initially.
2. **Add integration façades, not duplicate logic.** New `apps/integrations/<app>` packages compose/delegate to domain services; they may shape app-specific requests/responses/permissions but must not reimplement state machines.
3. **Extract services incrementally.** Move stable use-case logic from views into `services/` or domain service modules, keeping transactions, locks, audit, and notification side effects intact.
4. **Compatibility first.** Re-export/imports/URL aliases during transition; avoid breaking clients/serializer shapes unless versioned.
5. **One writer per aggregate.** Domain apps own tables/transactions; integration packages own app-facing contracts; shared core owns utilities.
6. **Content-aware directories.** Do not create empty folders; add documentation/contracts/tests only when meaningful.
7. **Verification after each step.** Run the full suite, Django check, migration check, compile, URL/import/permission checks, and docs consistency before proceeding.
8. **No production changes.** No deploy, merge, commit, push, database implementation, or security sign-off without explicit authorization.

---

## 3. High-level migration sequence

| Step | Scope | Main changes | Verification | Rollback |
|---|---|---|---|---|
| D0 | Documentation/baseline | Mark stale docs; add current audit/target references; record baseline | Full suite 96 passed after C4 (88 at C2 baseline; C3 added 5 booking service tests; C4 added 3 integration façade tests); check/migrations/compile | Docs-only revert |
| D1 | Authorization/mutation hardening | Add `IsActiveAccount` consistently; restrict booking update/delete; resolve profile pk; restrict/implement fleet assignment PATCH; align role classes; add tests | Full suite, permission/security tests, route checks | Revert code/tests per commit/backup; preserve API compatibility or version |
| D2 | Service extraction (incremental) | Extract stable booking/trip/delivery/payment/fleet use cases; keep views thin; add service tests | Full suite, transaction/rollback/idempotency/concurrency tests, route checks | Revert service extraction; retain views or compatibility layer |
| D3 | Integration façades | Add `apps/integrations/*` app-specific URLs/DTOs/permissions/tests; delegate to services/domain APIs | Full suite, contract/permission tests, URL/route checks | Remove façade/redirect; retain old APIs |
| D4 | Ownership/contract cleanup | Document/move API ownership as approved; add OpenAPI/contract artifacts; update five-app guides; subdivide tests with content | Docs consistency, schema/route tests, full suite | Revert moves/artifacts; retain compatibility modules |
| D5 | Future DB/polyglot/Redis (evidence-gated) | Future schema readiness, RLS/grants, load/security, polyglot/Redis assessments/contracts only if approved | Separate verification plans; no production DDL/deploy | Stop at assessment/contract; no code rollout |

D2-D4 should be one coherent but incremental workstream, not a single massive move. Each step should have a clear scope, expected behavior, tests, and rollback/backup.

---

## 4. Module/file migration map

### 4.1 Core/shared

| Existing | Proposed | Action | Notes / dependencies |
|---|---|---|---|
| `apps/common/authentication.py` | Retain; later `core/auth/authentication.py` with re-export | Retain + shim | Settings/default auth class imports; tests; avoid changing JWT behavior |
| `apps/common/permissions.py` | Retain; optionally `core/authz/permissions.py` + re-export | Retain + shim | All view/test imports; role semantics |
| `apps/common/exception_handler.py` | Retain; optionally `core/exceptions/handler.py` + re-export | Retain + shim | Error envelope/tests |
| `apps/common/views.py` | Retain; optionally `core/api/health.py` + re-export | Retain + shim | Health/readiness/auth-status routes/tests |
| `apps/common/urls.py` | Retain | Retain | Root API composition |
| `apps/organizations/services.py` | Retain; align with view helpers or centralize in `core/authz`/`services` | Refactor carefully | Duplicate `_membership`/`_managed_company_ids`; behavior parity |
| `apps/organizations/api/views.py` | Retain; later clarify ownership (companies/memberships vs vehicles/assignments) | Retain first | Fleet endpoints/tests; moving vehicle/assignment APIs later is higher risk |
| `apps/vehicles/models.py` | Retain; optional API/serializer layer later | Retain | Fleet APIs currently in organizations; moving requires contract/route tests |
| `apps/location_tracking/models.py` | Retain; optional API layer later | Retain | Driver location API currently in drivers |
| `apps/audit/*` | Retain; no API unless approved | Retain | Append-only policy/tests |
| Root `core/`, `services/`, `polyglot/`, `infrastructure/`, `contracts/` | Create only with content/decisions | Add later | Avoid empty folders; no premature infrastructure |

### 4.2 Customer/driver/fleet/delivery/notification domains

| Existing | Proposed | Action | Notes / dependencies |
|---|---|---|---|
| `apps/customers/models.py`, `serializers/profile.py`, `api/views.py`, `urls.py` | Retain; add `integrations/customer_mobile` façade later | Retain + integration | Profile/address tests; `/profile/me/` canonical; pk ambiguity fix |
| `apps/drivers/models.py`, `serializers/*`, `api/views.py`, `urls.py`, `pagination.py` | Retain; add `integrations/driver_mobile` façade later | Retain + integration | Assignment/profile/location tests; optional API ownership move later |
| `apps/organizations` fleet endpoints | Retain; add `integrations/fleet_management` façade later | Retain + integration | Org/vehicle/assignment tests; ownership clarification |
| `apps/bookings/models.py`, `serializers/booking.py`, `api/views.py`, `urls.py` | Retain; extract services; add customer/driver façades | Retain + services/integration | Booking/assignment/cancel/assign tests; compatibility aliases |
| `apps/trips/models.py`, `serializers/trip.py`, `api/views.py`, `urls.py` | Retain; extract services; add driver/customer façades | Retain + services/integration | Start/complete/cancel/rollback/history tests; aliases |
| `apps/deliveries/models.py`, `serializers/*`, `api/views.py`, `urls.py` | Retain; extract services; add delivery-management façade | Retain + services/integration | Full workflow/proof/customer restrictions tests |
| `apps/payments/models.py`, `api/views.py`, `urls.py` | Retain; extract services; add integration façades | Retain + services/integration | Cash idempotency/refund/method tests |
| `apps/notifications/models.py`, `serializers.py`, `services.py`, `templates.py`, `api/views.py`, `urls.py` | Retain; add integration façade; admin/templates only if approved | Retain + integration | Inbox/read/template tests |
| `apps/bookings` + `apps/trips` + `apps/deliveries` assignment/booking logic | Shared use-case/services where rules converge; keep domain differences explicit | Refactor incrementally | Avoid merging distinct state machines; concurrency/rollback tests |
| `apps/accounts/models.py` | Retain; identity/provisioning facade later | Retain | Profile resolution; no schema change |

### 4.3 URL/routing

| Existing | Proposed | Action | Notes |
|---|---|---|---|
| `api/v1/urls.py` | Retain; add integration URL includes/composition later | Retain + extend | Route tests; aliases; avoid duplicate routes where possible |
| `apps/bookings/urls.py`, `apps/trips/urls.py` | Retain canonical + compatibility aliases initially | Retain | Route equivalence tests; deprecate aliases only with version/approval |
| `apps/customers/urls.py`, `drivers/urls.py`, `deliveries/urls.py`, `payments/urls.py`, `notifications/urls.py`, `organizations/urls.py` | Retain; integration packages may include their own URLs later | Retain + extend | Permission/contract tests |
| DRF format-suffix routes | Review and remove unnecessary suffix surface in a versioned change | Defer | Extra contract surface; tests/docs |

### 4.4 Tests

| Existing | Proposed | Action | Notes |
|---|---|---|---|
| `tests/test_*.py` root files | Retain during transition; add `tests/unit`, `integration`, `permissions`, `security`, `end_to_end` with content | Retain + subdivide | Do not move all at once; preserve collection/DB fixtures |
| `tests/conftest.py` | Retain; optionally refactor schema fixture into `tests/integration/conftest.py` later | Retain | DB gating/schema creation behavior |
| Placeholder `test_api_integration.py` | Replace with real API-root test or implement an API root intentionally | Modify | Never replace a real test with a placeholder assertion |
| New regression tests for A1-A6/business rules | Add under relevant test folders | Add | Permission/mutation/edge coverage |

### 4.5 Documentation

| Existing | Proposed | Action | Notes |
|---|---|---|---|
| `docs/architecture/current-backend-architecture-audit.md` | Keep as current audit | Add/update | Source of truth for Phase A |
| `docs/architecture/target-architecture.md`, `architecture-migration-map.md` | Keep as proposal | Add/update | Review/approval record |
| `docs/architecture/backend-architecture.md`, `modular-architecture.md` | Mark stale/replace relevant sections; retain history where useful | Update after approval | They conflict with implemented fleet/payment/notification APIs |
| `docs/applications/*` | Align with integration packages/contracts; add `docs/five-applications/*-integration.md` | Update/add | Frontend integration accuracy |
| `docs/reports/*` | Mark older reports/superseded where needed; update test counts/status | Update | Avoid conflicting status |
| `README.md` | Add structure/limits/schema-file reference; link CONTRIBUTING/CHANGELOG | Update | Accuracy |
| Required onboarding/development/testing/five-app/future-DB docs | Add when Phase G/F work begins | Add later | Content-aware, not empty placeholders |

### 4.6 Infrastructure/polyglot/database

| Existing | Proposed | Action | Notes |
|---|---|---|---|
| No Docker/Compose | Add only when approved/local need exists; no deployment | Defer | Avoid unnecessary infrastructure |
| No Redis/Celery/worker | Add design/runbooks/tests only with measured need; no code now | Defer | DB remains authoritative |
| No Rust/C++ sources | Keep assessments/contracts only; no code until approved | Defer | Build/test gates |
| No migrations/SQL schema | Future DB readiness/schema ownership/migration plan; no production DDL | Defer | External schema/RLS/grants; README schema-file mismatch |
| No committed OpenAPI | Add generated/committed contract artifacts when integration boundaries stabilize | Later | Avoid churn; include schema/tests |

---

## 5. File-level examples (illustrative, not executed)

- `apps/common/authentication.py` -> retain; later `core/auth/authentication.py` + `apps/common/authentication.py` re-export.
- `apps/common/permissions.py` -> retain; later `core/authz/permissions.py` + re-export.
- `apps/bookings/api/views.py` -> retain; extract `services/bookings.py` use cases; views delegate; keep `BookingViewSet`/actions/URLs until façade migration.
- `apps/organizations/api/views.py` -> retain; later decide whether vehicle/assignment APIs move to `apps/vehicles/api` or remain fleet/organization-owned; add compatibility routes if moved.
- `tests/test_new_workflows.py` -> retain; add regression tests for pending-account access, booking post-dispatch update/delete, profile pk, fleet PATCH, address/payment-method CRUD, delivery cancel edges, template catalog.
- `docs/applications/fleet-management/api-reference.md` -> keep current; add integration-package/contract references when D3/D4 begins.
- `docs/architecture/backend-architecture.md` -> mark stale sections (fleet/business APIs, payments/notifications API status) and replace with current audit/target references.

These examples are not instructions to move everything at once; they illustrate retain/re-export/extract patterns.

---

## 6. Verification gates per step

Before considering a step complete:

1. **Tests:** full suite with `RUN_DB_TESTS=1` and disposable PostgreSQL; targeted new/regression tests; non-DB suite when DB unavailable.
2. **Django:** `manage.py check`; app discovery/import check; URL resolution/route equivalence; serializers/permissions.
3. **Migration/schema:** `makemigrations --check --dry-run` (no changes); no production DDL; confirm managed=False assumptions.
4. **Compile:** `python -m compileall` for Python; no Rust/C++/Redis tests unless those components exist.
5. **Circular dependencies/imports:** inspect import graph/domain dependencies; no new cycles; keep compatibility shims.
6. **Permissions:** pending/suspended/active, customer/driver/fleet/ops, org isolation, write-role checks, object scoping.
7. **API/contracts:** route/equivalence tests; serializer/read-only fields; error format; versioning/deprecation if breaking.
8. **Concurrency/transactions:** assignment accept/cancel, trip start/complete, payment idempotency, rollback/audit/notification behavior.
9. **Docs:** status labels, endpoint/permission/test consistency, no stale "not implemented" claims that contradict code; update reports/test counts.
10. **Operational:** no deploy/merge/commit/push/DB implementation/security sign-off without authorization; backup/checkpoint if Git unavailable.

---

## 7. Rollback and recovery

- Before structural changes, create an external repository archive/backup (or use a working VCS workflow) because Git CLI is unavailable. Record the backup path/date and what it contains.
- Prefer retain/re-export/compatibility over deletion. If a step fails, revert the structural/service changes while retaining tests/docs, or restore from backup.
- Keep domain APIs active until integration façades/contracts are proven; do not remove old URLs/serializers in the same step as a move.
- For database/schema work (future phase), use the approved external schema/backup/rollback plan; never run DDL against production in this milestone.
- No commit/merge/push/deploy without explicit authorization. If a commit workflow becomes available, use a dedicated feature branch and review the diff before committing.

---

## 8. Approval checklist

1. Approve the pragmatic target (retain domain apps + integration façades + incremental services) or require the directive's flat structure with compatibility modules.
2. Approve the migration sequence D0-D5 and the one-step/verification/rollback rules.
3. Approve the specific moves/reclasses in this map, especially any future ownership moves (vehicles API, location API, organization/fleet API split).
4. Approve the authorization/mutation hardening and regression test scope (A1-A6).
5. Approve documentation updates/replacement of stale architecture docs and addition of required five-app/onboarding/testing/future-DB docs.
6. Confirm no production DB/deploy/merge/commit/push/security sign-off, and confirm the backup/version-control approach given Git CLI unavailability.
7. Confirm Rust/C++/Redis/microservices/future PostgreSQL DDL remain unimplemented/evidence-gated.

### 8.1 Status update and decision record (2026-12-26)

- **C2 authorization/mutation hardening:** approved with the proposed scope and implemented. Added `IsActiveAccount` to the customer profile/address/delivery classes and booking cancel; restricted booking update/delete to `requested`/`quoted` with no active assignment; fixed profile detail pk resolution while preserving `/profile/me/`; removed PATCH from `DriverVehicleAssignmentViewSet`; aligned `IsFleetManager` with owner/manager; fixed `/fleet/me/` to use `company_memberships`; added five regression tests. Current suite: 96 passed, 0 failed (88 at C2 baseline; C3 added 5 booking service tests; C4 added 3 integration façade tests).
- **C3/C4 approach:** approved as a pragmatic modular monolith with retained domain apps, incremental service extraction, and content-aware integration façades. No structural moves have been made.
- **Backup/version control:** approved a fresh external archive before structural changes. The pre-C2 archive is verified (227 files, 283,199 bytes, all hashes matched); Git CLI remains unavailable.
- **Admin/dispatch:** confirmed out of scope for this milestone; no role/API invented.
- **Legal documents:** proceeding with implementation documentation while keeping the TINKAX terms draft-only pending confirmation of legal name, first publication year, contributor/assignment records, and governing law.
- **C3/C4/C5/C6:** C3 service extraction started (booking services extracted with tests); C4 customer_mobile integration façade implemented and verified (delegates to domain viewsets, no state-machine duplication); C5 decision registers, C6 final verification pending.

**Current status:** C2 and C4 customer_mobile façade are implemented and verified; C3 booking service extraction implemented. C5/C6 pending. No structural moves, migrations, deployments, commits, or merges have been made.