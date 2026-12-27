# Polyglot Backend Architecture — Final Reference

**Product:** Swift Salone (TINKAX BILTƐK)  
**Status:** Implemented architecture for the current MVP, with evidence-gated polyglot options.  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy

---

## 1. Architecture decision

Swift Salone uses a **modular monolith** with one Python/Django/DRF primary backend, one authoritative PostgreSQL/Supabase database, and Supabase Auth. The five applications are clients, not five backends.

The monolith is organized by business domain so future extraction is possible without a big-bang rewrite. C++, Rust, and Redis are not deployed in the current MVP. They are documented options with explicit entry gates (see §12).

### Why this is the simplest reliable architecture

- Existing workflows and tests are in Django; migration would risk regressions without measured benefit.
- Most load is database/IO and workflow orchestration, not CPU-bound native computation.
- A monolith keeps transactions and business rules co-located, reducing distributed-consistency risk.
- Domain modules already provide internal service boundaries (models, serializers, views, services).

---

## 2. Service map

| Component | Language/framework | Responsibility | Database | External exposure |
|---|---|---|---|---|
| Primary API | Python 3.11 / Django 5.2 / DRF | All HTTP APIs, auth integration, authorization, business workflows | PostgreSQL/Supabase | `/api/v1/` |
| Supabase Auth | Managed identity | Signup/login/token issuance, credential lifecycle | Supabase Auth | External client identity |
| PostgreSQL/Supabase | Relational DB | Authoritative business data, constraints, transactions | — | Internal/private |
| Redis | Not deployed | Optional cache/rate limit/queue/realtime later | — | Internal only (if added) |
| C++ | Not deployed | Conditional compute/optimisation service (future) | Shared/read-only or internal | Internal (if added) |
| Rust | Not deployed | Conditional high-concurrency/event service (future) | Shared/read-only or internal | Internal (if added) |

Applications:

1. Customer Mobile
2. Driver Mobile
3. Fleet Management Portal
4. Notification Management Portal
5. Delivery Management Portal
6. Administration & Dispatch (existing web portal; retained)

---

## 3. Domain boundaries and data ownership

| Domain | Owned data | Write access | Notes |
|---|---|---|---|
| Accounts/identity | `public.users` profiles | Supabase Auth + profile provisioning flow | JWT `sub` resolves to `auth_user_id`; no client-supplied identity |
| Customers | customer profiles, addresses | Customer/own | Object-level scoping |
| Drivers | driver profiles, availability, location | Driver/ops | Verification changes require product/admin flow |
| Organizations | companies, memberships | Company owner/manager | Strict org isolation |
| Vehicles | vehicles, driver-vehicle assignments | Fleet owner/manager | Duplicate active assignment checks |
| Bookings | bookings, stops, assignments | Customer create/cancel; fleet assign; driver accept | Row locks, status transitions |
| Trips | trips, status history | Driver start/complete; customer/driver cancel before start | Status history audit |
| Deliveries | delivery requests, items, proof | Customer create; fleet assign; driver/ops progress | Proof metadata; upload pending |
| Payments | methods, payments, transactions, refunds | Customer requests/refund; driver/ops cash settlement; future provider | Idempotency; no auto-approval refunds |
| Notifications | notifications | System/events; user read/mark read | In-app only currently |
| Audit | audit logs | System writes only | Append-only by policy; no update/delete API |

Rules:

- One owner per mutable record. Other components read via API/events or read-only queries within documented boundaries.
- Financial and trip records are never stored only in Redis/cache.
- Cross-domain state changes use transactions within the monolith where they share a database; future cross-service workflows use outbox/idempotent events.

---

## 4. Authentication and authorization

- Supabase Auth owns credentials. Clients send `Authorization: Bearer <JWT>`.
- Django verifies signature (JWKS), issuer, audience, expiry, and required claims; resolves `sub` to `public.users.auth_user_id`.
- Identity is never accepted from a request body/query.
- Permissions:
  - `IsSupabaseAuthenticated`: valid profile resolution.
  - `IsActiveAccount`: `account_status == active`.
  - `IsCustomer`/`IsDriver`: profile type.
  - `IsCompanyMember`/`IsFleetManager`: company role (`owner/manager/dispatcher/staff`).
  - Object-level queryset scoping for customer/driver/org resources.
- Admin: schema has no platform-admin flag. `IsAdmin`/`IsBusinessUser` currently mean company owner. Platform-admin API is blocked pending product confirmation.
- Privilege escalation: read-only fields, server-resolved foreign keys, role checks on every write, no mass assignment.

---

## 5. API and contracts

- Base: `/api/v1/`; compatibility aliases for bookings/trips retained.
- Style: REST/JSON, page-number pagination (25 default), deterministic ordering, structured errors:
  `{"error": {"code": <status>, "message": ..., "details": ...}}`.
- OpenAPI: `/api/v1/schema/`; Swagger: `/api/v1/docs/`.
- Actions: explicit state-transition endpoints (`assign`, `accept`, `reject`, `start`, `complete`, `cancel`, `pickup`, `in_transit`, `delivered`, `unassign`) rather than arbitrary status PATCHes where unsafe.
- Idempotency: payment cash settlement requires an idempotency key; duplicate keys return the existing payment for the same booking/user.
- Internal contracts: service functions in `apps/*/services.py`; future internal gRPC/event contracts must define request/response, auth, errors, timeouts, retries, idempotency, versioning, health.

### Current endpoint groups

- Customers: profile, addresses, bookings, delivery requests, cancel/assign actions.
- Drivers: assignment list/accept/reject, profile/availability, location history/create, trips start/complete/cancel.
- Fleet: memberships/companies, vehicles, assignments, drivers, unassign.
- Deliveries: create/list/update/cancel, assign/pickup/in_transit/delivered/cancel.
- Payments: history, payment methods, cash settlement, refund request.
- Notifications: list/unread/mark read/templates.

Full details: `docs/integrations/api-reference.md` and application API references.

---

## 6. Redis responsibilities and failure behavior (not deployed)

If Redis is introduced, it is subordinate to PostgreSQL:

- Cache: reference/derived data, short TTL, cache-aside, invalidation on writes; DB is authoritative.
- Rate limiting: distributed counters; define fail-open/fail-closed per endpoint; DRF throttles remain the default fallback.
- Queues: background notification/email/SMS/analytics workers; acknowledge/retry/dead-letter; idempotent consumers; transactional outbox for critical events.
- Realtime: Pub/Sub or Streams for ephemeral fan-out; not the system of record.
- Temporary dispatch state: only with TTL/rebuild/recovery rules; never the only record of a booking/payment/trip.

Failure behavior:

- Cache unavailable: serve stale within policy or read DB; do not fail safe reads unnecessarily.
- Queue unavailable: accept/record work outbox, retry when Redis returns; never lose critical financial/trip state (DB/outbox).
- Rate limiter unavailable: define per-endpoint policy; default fail-closed for abuse-sensitive endpoints, fail-open for read-only where appropriate.
- Persistence: AOF/RDB/replication if event/queue durability is required; otherwise document data loss for ephemeral data.
- Security: AUTH/TLS, private network, memory limits, monitoring, no public exposure.

No Redis keys/queues are implemented today.

---

## 7. Background processing

Current: synchronous in-request workflows with DB transactions and audit writes; notification creation is best-effort after commit (failures logged, business transaction preserved).

Recommended when volume grows:

- Transactional outbox in PostgreSQL for reliable events.
- Worker (Celery/RQ or other) consuming outbox/queues with retries, backoff, idempotency, dead-letter, and monitoring.
- Notification delivery after provider selection; external channels must be verified before use.
- Do not process payments/trips only asynchronously without a durable authoritative record and reconciliation.

---

## 8. Error handling, idempotency, and consistency

- DRF structured errors; unexpected 500s logged without secrets; no stack traces to clients.
- State transitions use row locks and explicit status guards.
- Duplicate assignment prevention: active assignment checks; driver-vehicle active assignment checks; booking duplicate active offer checks.
- Cash settlement idempotency via key and existing-payment checks.
- Refunds validate remaining amount and start as `requested` (approval pending).
- Cross-record consistency: booking/delivery/assignment/trip updates are transactional where they share the database.
- Audit writes occur in the same transaction as critical state changes.

---

## 9. Observability and operations

- Health/readiness endpoints; Django logs; structured errors.
- Required additions before production: request metrics (latency/status), DB query/connection metrics, queue/worker metrics, alert rules, audit/security event monitoring, log redaction, trace IDs.
- Startup/shutdown: graceful drain, DB connection health, migration/rollback runbook.
- Secrets: env/secret manager; no secrets in client bundles/logs.

---

## 10. Deployment topology (recommended MVP)

```
Clients (Customer/Driver/Fleet/Notification/Delivery portals)
        | HTTPS / Supabase JWT
        v
Load balancer / reverse proxy (TLS, rate limits)
        |
 Django/DRF app instances (stateless, horizontal)
        |
 PostgreSQL/Supabase (primary, backups, pooling)
        |
 Redis (optional, private) / workers (optional)
```

- No automatic production deployment. Migration/rollback plan and approval required.
- Domain schema remains externally owned; Django does not run DDL against production.
- Containerization optional for reproducibility; Docker Compose for local dev only if adopted.

---

## 11. Performance and scalability

- Pagination, select_related/prefetch, deterministic ordering, row locks.
- Baseline required before optimization: API latency/throughput, DB plans, booking/assignment concurrency, location ingest, notification processing.
- Optimize indexes/queries first; then caching/async; then native services only with benchmarks.
- Horizontal scaling of the stateless app is feasible with a shared DB; watch DB connections/locks.
- Location ingest and notification volume are the likely scaling constraints; no load data yet.

---

## 12. Polyglot entry gates

| Technology | Candidate | Entry gate |
|---|---|---|
| C++ | Geospatial/route computation, matching/optimisation | Profiled hot path, DB/query/caching insufficient, benchmark plan, contract, tests, build/deploy |
| Rust | High-concurrency location ingestion, event processing | Measured throughput/concurrency/locking requirement, safety/performance case, contract, tests, benchmark |
| Redis | Cache, rate limit, queue, realtime | Measured need, failure/recovery design, TTL/invalidation, data ownership rules, operational runbook |

Extraction must include: responsibility, stable interface, auth/authz, error codes, timeout/retry/idempotency, versioning, health, tests, deployment, rollback, and measurable improvement. Until then, keep the monolith.

---

## 13. Decisions and unresolved items

- Platform-admin role: unresolved (schema lacks it).
- Fare/commission/cancellation/refund/verification rules: unresolved.
- Payment provider: unresolved.
- Notification channels/templates/retention: unresolved.
- Realtime transport: unresolved.
- File upload/storage policy: unresolved.
- C++/Rust/Redis: intentionally not introduced; revisit only with evidence.

These are tracked in `docs/reports/outstanding-issues.md` and the requirements traceability matrix.