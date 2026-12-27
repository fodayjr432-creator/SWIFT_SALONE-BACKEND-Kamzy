# Testing and Quality Assurance Report

**Product:** Swift Salone (TINKAX BILTƐK)  
**Test runner:** pytest + pytest-django  
**Django:** 5.2.19 | **Python:** 3.11  
**Database for verification:** disposable local PostgreSQL 18 (test only)

## 1. Execution results

| Metric | Value |
|---|---|
| Total tests | 93 |
| Passed | 93 |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |

Command (with a provisioned disposable test database):

```powershell
$env:DJANGO_SECRET_KEY="..."
$env:DATABASE_URL="postgres://postgres@127.0.0.1:5433/swift_salone_test?sslmode=disable"
$env:RUN_DB_TESTS="1"
python -m pytest -q
```

`python manage.py check`: 0 issues. `python manage.py makemigrations --check --dry-run`: no changes detected (models are unmanaged; Supabase/PostgreSQL owns the schema).

Without `RUN_DB_TESTS=1` or a valid `DATABASE_URL`, DB-marked tests are skipped and only non-DB tests run.

## 2. Test files and coverage

| File | Focus | Tests |
|---|---|---|
| `tests/test_serializers.py` | Booking create/read-only/stops, delivery serializer field mapping, removed-field rejection, model metadata | 13 |
| `tests/test_permissions.py` | Customer/driver/active-account/Supabase auth/fleet roles/ownership; booking read-only fares | 11 |
| `tests/test_authentication.py` | JWT header parsing, missing/malformed/missing-subject, invalid subjects | 11 |
| `tests/test_database_workflows.py` | Booking atomicity/rollback, trip start rollback, ordering equivalence, core DB workflows | 13 |
| `tests/test_new_workflows.py` | Driver profile/location, booking audit/notification/cancel, fleet isolation/vehicles/assignments/unassign/write roles, booking assign/accept, full delivery workflow/proof/customer blocking, cash idempotency/refunds, profile update/notifications/trip cancel, C2 authorization/mutation hardening | 19 |
| `tests/test_booking_services.py` | Booking service extraction: cancel/assign business rules, audit/notification, scoping, error handling | 5 |
| `tests/test_integration_customer_mobile.py` | Integration façade delegation: customer profile/address routes delegate to domain viewsets; scoping and auth preserved | 3 |
| `tests/test_optimisation.py` | Query ordering/selection invariants, route equivalence, database metadata | 9 |
| `tests/test_concurrency.py` | Concurrent assignment accept: one winner (200/400) | 1 |
| `tests/test_readiness.py` | Readiness 200/503 and no DB error leakage | 2 |
| `tests/test_api_routes.py` | Health/auth-status routes | 2 |
| `tests/test_routes.py` | Route/serializer route invariants | 6 |
| `tests/test_api_integration.py` | Placeholder API-root test | 1 |

## 3. What the tests verify

- Booking create validation, read-only fields, nested stops with server-set booking, atomicity/rollback on stop failure, deterministic ordering, and audit/notification creation.
- Trip start/complete/cancel authorization, status guards, assignment activation, history/audit, and rollback when history write fails.
- Driver availability-only update, invalid-choice rejection, location validation (lat/long ranges), location ownership/pagination, and audit.
- Fleet organization isolation: manager create/update vehicle, cross-org denial, duplicate active driver/vehicle assignment prevention, unassign, customer denial, and staff write denial with manager allowance.
- Booking assign by fleet owner/manager, offered/active guards, driver accept, customer notifications, duplicate accept rejection.
- Full delivery create → fleet assign → driver accept → pickup → in-transit → delivered with proof; customer cannot deliver; booking completion and notification.
- Cash settlement idempotency (same key returns existing payment), duplicate settlement rejection, driver authorization, customer 403, payment history, refund request, and over-refund rejection.
- Customer profile update (`/profile/me/`), notification list/unread count/mark read, and trip cancellation before start.
- C2 hardening: pending-account denial on profile/address/booking/delivery endpoints and booking cancel; booking mutation restrictions before/after dispatch and for quoted bookings; profile detail pk resolution with `/profile/me/` preserved; fleet assignment PATCH removal (405); `/fleet/me/` membership lookup for owner/manager; `IsFleetManager` owner/manager semantics.
- Concurrency: two simultaneous accepts produce one 200 and one 400; the assignment is accepted exactly once.
- Readiness masking database errors (503, no internal detail).
- Permissions, JWT parsing, serializer metadata, and route invariants.

## 4. Limitations and not executed

- Live Supabase JWT/JWKS/issuer/audience verification is not exercised; auth tests use local `SupabaseUser` fixtures and token-header parsing.
- The disposable test schema was created from unmanaged models with Django `schema_editor`. It does not validate the production Supabase DDL, constraints, indexes, triggers, RLS, grants, or privileges.
- Payment provider callbacks/settlement, push/SMS/email delivery, realtime/WebSocket, file uploads, and external notification templates are not implemented/tested.
- No load/performance/profiling tests, chaos/failover tests, or migration/restore drills were run.
- Redis/C++/Rust are not deployed; no tests apply.
- `tests/test_api_integration.py` remains a placeholder for an API root that does not exist.

## 5. Required before production sign-off

1. Provision a test Supabase/PostgreSQL database from the approved schema; run the full suite plus schema/RLS/grants assertions.
2. Validate live Supabase JWT verification, key rotation, and error behavior.
3. Add tests for addresses CRUD, delivery cancellation edges, payment method CRUD, refund approval/settlement, and template catalog behavior.
4. Add load/performance, security, and failover tests; run migration/rollback drills.
5. Replace the placeholder API-root test or implement an API root intentionally.
6. Add endpoint-specific rate-limit/abuse tests for payments/refunds/assignment/location.

## 6. Quality gates

- All 96 tests pass.
- Django check and migration consistency pass.
- No secrets in tracked source.
- New endpoints have authorization and object-scope tests.
- Outstanding external integrations are documented, not claimed complete.