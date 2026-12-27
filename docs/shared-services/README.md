# Shared Backend Services — Swift Salone

**Architecture:** modular monolith (Django/DRF). "Services" are domain modules with API/service boundaries. No polyglot or Redis service is deployed in the current MVP.

## Shared capabilities

### 1. Authentication and identity
- Supabase Auth owns credentials/sessions; Django validates Bearer JWTs and resolves `sub` to `public.users`.
- Shared: `apps/common/authentication.py`, `apps/common/permissions.py`, `apps/common/exception_handler.py`.
- Rules: verified identity only, active account, role/object permissions, no client-supplied identity, no mass assignment.
- Failure: invalid/missing token → 401; inactive/wrong role → 403; missing profile → 401/404 per endpoint.

### 2. Booking and dispatch
- `apps/bookings`: bookings, stops, assignments, create/cancel/assign actions.
- `apps/drivers`: assignment accept/reject, trip start/complete/cancel.
- Concurrency: row locks, offered/active status guards, duplicate checks, atomic notification/audit writes.
- Dispatch assignment is performed by a fleet owner/manager of the vehicle's organization; no separate dispatch role is implemented.
- Failure behavior: validation → 400; not found/not allowed → 404/403; invalid transition → 400; internal failure → 500 with rollback and audit where required.

### 3. Notifications
- `apps/notifications`: in-app inbox, unread filter/count, mark read/all read, static template catalog.
- Event creation is a side effect of committed business actions; failures are logged and do not roll back the business transaction.
- External channels/templates/retry/admin creation are not implemented.
- Recipients are user-scoped; a user cannot read another user's notification.

### 4. Payments
- `apps/payments`: methods, payments, transactions, refunds.
- Cash settlement: driver assigned to the booking or fleet owner/manager of the vehicle's organization; booking must be completed; idempotency key; duplicate settlement blocked; customer notified.
- Refund requests: customer or ops; remaining-amount validation; status `requested` (no auto-approval).
- Online providers/callbacks/settlement are not implemented. PostgreSQL is authoritative.

### 5. Location and realtime
- `apps/location_tracking`: validated driver location create and own paginated history.
- No WebSocket/SSE/push broadcast or customer tracking endpoint yet.
- High-volume path: index/retention review and batching/queueing only after measurement.

### 6. Audit
- `apps/audit`: AuditLog written for key transitions (booking create/cancel/assign, driver availability, assignment accept, trip start/complete/cancel, delivery progress/cancel, payment verified/refund requested, fleet assignment/unassign).
- Writes occur in the same transaction as critical state changes where implemented.
- No public update/delete/read API; append-only by policy. DB-level immutability/RLS is unverified.

### 7. Fleet/vehicle/org
- `apps/organizations`: companies, memberships, vehicles, driver-vehicle assignments.
- Owner/manager writes; scoped querysets; duplicate active assignment prevention; unassign closes the assignment.
- `apps/vehicles`: vehicle records and the assignment model.

## Shared contracts

- External REST: `/api/v1/`, JSON, page-number pagination (25 default), structured errors, ISO-8601 UTC, UUID references.
- Internal: in-process service calls within the monolith; future internal gRPC/event contracts must define auth, errors, timeouts, retries, idempotency, versioning, and health.
- Idempotency: cash settlement requires a key; state transitions use status guards/row locks; consumers of future queues must dedupe.
- Health: `/api/v1/health/`, `/api/v1/ready/`; readiness checks DB and masks errors.

## Failure/availability behavior

- PostgreSQL unavailable: readiness 503; writes fail closed; no partial business commits where transactions are used.
- Redis (not deployed) would be cache/queue/temporary state only; cache failure degrades to DB, queue failure uses outbox/retry, rate-limit policy is explicit. It must not hold authoritative bookings/payments/trips/audits.
- Notification delivery failure: logged; business state remains valid; retry/delivery-status design pending for external channels.
- Provider failure (payment): no fake confirmation; provider callbacks must be verified and reconciled.

## Data ownership

| Data | Owner |
|---|---|
| Users/identity | Supabase Auth + schema owner; Django resolves |
| Customer/driver/org/vehicle data | customers/drivers/organizations/vehicles |
| Bookings/stops/assignments | bookings |
| Trips/history | trips |
| Deliveries/proof | deliveries |
| Payments/refunds | payments |
| Notifications | notifications |
| Audit | audit |
| Location | location_tracking |

Cross-domain state changes are coordinated transactionally within the monolith. Future async workflows need an outbox/idempotent consumer and clear ownership.

## Testing the shared layer

- `tests/test_permissions.py`, `test_authentication.py`, `test_serializers.py`, `test_optimisation.py` for shared behavior.
- `tests/test_database_workflows.py`, `test_concurrency.py`, `test_new_workflows.py`, `test_readiness.py` for DB workflows, concurrency, new endpoints, and readiness.
- 96/96 pass with `RUN_DB_TESTS=1` on disposable PostgreSQL. Live Supabase/RLS/providers remain unverified.