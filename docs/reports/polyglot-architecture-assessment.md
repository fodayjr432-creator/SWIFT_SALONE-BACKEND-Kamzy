# Polyglot Backend Architecture Assessment

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Purpose:** Evaluate the existing Django backend and determine where Python, C++, Rust, PostgreSQL, Supabase, and Redis are justified.  
**Status:** Assessment only. No C++ or Rust service was introduced. Redis was not introduced.

---

## 1. Existing backend architecture

Swift Salone uses a **modular monolith**: one Django project with domain apps (`accounts`, `organizations`, `customers`, `drivers`, `vehicles`, `bookings`, `trips`, `deliveries`, `payments`, `notifications`, `location_tracking`, `audit`) and one DRF API under `/api/v1/`.

- Django/DRF owns HTTP routing, serialization, permissions, authentication glue, and business workflows.
- Supabase Auth owns credentials and issues JWTs; Django validates the token and resolves `sub` to `public.users`.
- PostgreSQL/Supabase owns the relational schema. All domain models are `managed = False`; Django performs no DDL.
- Redis: not present.
- C++/Rust: not present.
- Deployment: not configured/performed in this workspace.

This is appropriate for the MVP. The application is stateless behind a load balancer and shares PostgreSQL. Splitting into microservices now would add network/transaction complexity without measured benefit.

---

## 2. Existing technology stack

| Technology | Current role | Assessment |
|---|---|---|
| Python 3.11 | Application language, business logic, API | Appropriate primary backend |
| Django 5.2 / DRF 3.16 | Web framework, REST API, permissions, pagination, throttling | Appropriate; retain |
| PostgreSQL via Supabase | Primary relational database | Appropriate for bookings, trips, fleets, payments, notifications |
| Supabase Auth | Identity/credential lifecycle | Appropriate for MVP; JWT verification must be live-tested |
| Redis | Not used | Optional later for cache/rate limiting/queues; not required for correctness |
| C++ | Not used | No measured performance requirement |
| Rust | Not used | No measured concurrency/safety requirement |

---

## 3. Current service responsibilities

The monolith's modules and their responsibilities:

- `accounts`: identity profile resolution from Supabase subjects.
- `customers`: customer profiles, addresses, ownership scoping.
- `drivers`: driver profiles, assignments, accept/reject, availability, location.
- `vehicles`: vehicle records and driver-vehicle assignments.
- `organizations`: transport companies and company roles.
- `bookings`: booking lifecycle, stops, dispatch assignment, cancellation.
- `trips`: trip execution, status history, start/complete/cancel.
- `deliveries`: delivery requests, items/proof models, workflow transitions.
- `payments`: payment methods, payments, transactions, refunds (cash settlement implemented; provider flows absent).
- `notifications`: in-app notifications and event generation.
- `location_tracking`: driver location records.
- `audit`: audit events for key transitions.
- `common`: authentication, permissions, exception handling, health.

Shared business logic lives in these modules; applications are client contracts, not separate services.

---

## 4. Recommended technology allocation

### 4.1 Python/Django/DRF — primary backend (retain)

Keep in Python:

- Customer, driver, fleet, delivery, and administrative business workflows.
- Authentication integration and authorization.
- Booking/dispatch state machines and concurrency controls.
- Payments/refunds records and cash settlement.
- Notification generation and in-app delivery.
- Audit writes.
- API contracts and documentation.

Rationale: existing code and tests are working; these domains are workflow-heavy, integration-heavy, and benefit from DRF's ecosystem. Rewriting them in C++/Rust would not provide a meaningful engineering benefit and would risk regressions.

### 4.2 C++ — evaluate only for measured compute-heavy components

C++ is a candidate only if profiling shows a hot path that cannot be solved by indexing, query optimization, caching, or Python/PostgreSQL. Candidate areas:

- High-throughput geospatial calculations (route distance/duration, geofencing, map matching) if they dominate CPU and cannot use a database extension/library efficiently.
- Optimisation/matching algorithms (driver assignment/cost minimisation) if they become computationally intensive and are not solvable with existing queries/algorithms in Python.
- Specialized systems-level control if required by an external component.

C++ is **not justified now**: no benchmark, no measured bottleneck, no toolchain in the workspace, and the existing matching/assignment logic is small and database-bound. If introduced later, it must be a separate service/library with a versioned contract, input validation, error handling, resource management, memory-safety practices, unit/interface tests, build configuration, and deployment docs.

### 4.3 Rust — evaluate only for measured concurrency/throughput or safety-critical components

Rust is a candidate for:

- High-concurrency location ingestion/processing if ingest throughput exceeds PostgreSQL/HTTP capacity.
- Real-time event processing with strong memory safety and backpressure needs.
- Selected background workers if Python/queues prove insufficient.

Rust is **not justified now**: location writes are modest for MVP, the monolith is stateless, and no load data exists. If introduced, document the reason, contract, concurrency model, error handling, tests, benchmarks, and deployment.

### 4.4 PostgreSQL/Supabase — authoritative relational store

Keep all business records authoritative in PostgreSQL. Supabase can provide managed Postgres, auth, storage, and RLS. Never make payments, bookings, trips, audits, or fleet assignments depend solely on Redis or another ephemeral store.

### 4.5 Redis — optional, explicitly scoped

Redis is not required for MVP correctness. If introduced, use it only for:

- Cached reference/static data and short-lived derived data (e.g., location freshness) with explicit invalidation.
- Rate limiting (replacing/in addition to DRF throttles) with distributed counters.
- Temporary dispatch/assignment state that can be rebuilt or that has a short TTL, never as the only record of a booking/payment/trip.
- Background task queues (e.g., Celery/RQ) for notifications, emails, SMS, and analytics, with retries and a durable outbox/journal for critical events.
- Pub/Sub or Streams for ephemeral fan-out, with persistence/recovery documented.

Required design if adopted:

- Key naming prefix per environment/service, TTLs, and invalidation rules.
- Cache-aside with PostgreSQL as source of truth; stale-window and refresh behavior.
- Queue acknowledgment, retries, dead-letter handling, and duplicate-event idempotency.
- Fail-open or fail-closed behavior per use case (e.g., rate limiting fail-closed for abusive traffic; cache failure degrades to DB).
- Persistence (AOF/RDB) and replication if queue/event durability is required; otherwise accept loss of ephemeral data.
- AUTH/TLS/private network, no public exposure, memory limits, monitoring.

Redis must not become the permanent record for payments, bookings, trips, or audits.

---

## 5. Why each proposed technology is necessary

- **Python/Django/DRF:** necessary for the existing working API, rapid integration, and workflow complexity. It is the primary backend.
- **PostgreSQL:** necessary for transactional integrity, relationships, constraints, and reporting for multi-entity business records.
- **Supabase:** justified as managed Postgres/auth/storage if the product team accepts its operational model; otherwise equivalent managed Postgres + identity provider. It is not a second business database.
- **C++/Rust:** not currently necessary. They are contingent on measured bottlenecks/concurrency requirements and must earn their operational complexity.
- **Redis:** not currently necessary. It is contingent on a specific need (cache hit rate, distributed rate limiting, queue throughput, realtime fan-out) and must be paired with failure/recovery design.

---

## 6. What remains in Django / what may justify C++/Rust

Remain in Django: all CRUD, business rules, authorization, notifications, audit, payments records, delivery workflows, fleet management, API contracts.

May justify C++ (only after measurement): geospatial/route computations, matching/optimisation hot paths.

May justify Rust (only after measurement): high-throughput location ingestion, real-time event processing, selected high-concurrency workers.

No existing Django functionality should be migrated to C++/Rust without a measured benefit and a compatibility plan.

---

## 7. Where Redis provides measurable value

Potential measurable uses, each requiring a baseline:

- Rate limiting under bursty client traffic (distributed counters) if in-memory DRF throttles become insufficient across multiple app instances.
- Caching driver location snapshots/ETAs to reduce repeated location/history queries, with short TTLs and invalidation on updates.
- Background notification/email/SMS workers to decouple slow external calls from request latency.
- Temporary dispatch locks/state (with DB as source of truth) to reduce duplicate assignment races beyond row locks.
- Pub/Sub for ephemeral client fan-out, if a realtime transport is adopted.

If no baseline shows these needs, Redis adds operational cost without benefit.

---

## 8. Communication between services

Current and recommended:

- **External:** HTTPS REST/JSON under `/api/v1/`, versioned, OpenAPI/Spectacular, Supabase JWT bearer.
- **Internal (current):** in-process service functions/classes within the monolith; no network hops.
- **Internal future (if split):** REST for external-facing or simple queries; gRPC only if streaming/performance/codegen benefits justify it; events for asynchronous state changes.
- **Events:** use transactional outbox + idempotent consumers when reliable async workflows are required. Do not publish critical events before commit. Define event names, schemas, ownership, delivery guarantees, retries, and dead-letter behavior.
- **Timeouts/retries/idempotency:** define per contract; use idempotency keys for payments and state transitions; avoid infinite retries; use backoff and dead letters.
- **Versioning:** `/api/v1/` for external APIs; internal contracts versioned independently with compatibility rules.

---

## 9. Database ownership

| Data | Owner | Notes |
|---|---|---|
| Identity profiles (`public.users`) | Supabase/Postgres (schema owner); Django reads/resolves | Supabase Auth creates auth users; profile creation flow pending |
| Customers/addresses | PostgreSQL via Django | Customer-scoped |
| Drivers/vehicles/company membership | PostgreSQL via Django | Organization-scoped |
| Bookings/stops/assignments | PostgreSQL via Django | Transactional, row-locked |
| Trips/status history | PostgreSQL via Django | Transactional |
| Deliveries/items/proof | PostgreSQL via Django | Proof metadata; upload pending |
| Payments/methods/transactions/refunds | PostgreSQL via Django | Cash settlement; provider integration pending |
| Notifications | PostgreSQL via Django | In-app; external channels pending |
| Location updates | PostgreSQL via Django | High-volume; retention/index review needed |
| Audit logs | PostgreSQL via Django | Append-only by policy; no update/delete API |

Single ownership rule: a business record has one writer/owner. Cross-service reads should not duplicate mutable state. If a future service owns a table, other services use its API/events, not direct writes.

---

## 10. Security boundaries

- Internet: HTTPS only; Supabase JWT verification; role/scope checks; object-level authorization; rate limits; CORS allowlist; secure cookies/HSTS in production.
- Service-to-service (future): mTLS or signed internal tokens/JWT with narrow scopes; network policy; no shared long-lived secrets in client apps.
- Database: least-privilege roles; RLS/org isolation where Supabase is used; no service-role keys in frontends/builds; parameterized queries via ORM; migrations reviewed.
- Files: upload validation, size/MIME checks, storage isolation, signed URLs, no executable paths.
- Secrets: environment/secret manager; rotation; redaction; no secrets in logs/docs/git.
- Payments: callback/signature verification, idempotency, amount/currency checks, reconciliation, audit.
- Redis (if used): AUTH/TLS/private network, memory limits, no public exposure, separate logical DBs/pools per purpose.

---

## 11. Deployment requirements

- Django: WSGI/ASGI, gunicorn/uwsgi or container, env config, migrations handled by the external schema owner, health/readiness, graceful shutdown.
- PostgreSQL/Supabase: managed backups, connection pooling, TLS, monitoring, migration/rollback process, restore drills.
- Redis (if used): HA/replication or managed service, persistence policy, monitoring, backup/restore.
- C++/Rust (if introduced): build pipeline, artifacts, versioning, health checks, resource limits, rollout/rollback.
- Reverse proxy/load balancer, TLS, WAF/rate limits, centralized logs/metrics/traces, alerting.
- Separate staging/production; no automatic production deploys; migration/rollback plan and approval.

MVP deployment topology recommendation: one Django application (horizontal instances) + managed PostgreSQL/Supabase + optional managed Redis later. Keep the modular monolith until a service has a measured reason to split.

---

## 12. Performance considerations

- Baseline before optimizing: API latency/throughput, DB query plans, booking concurrency, assignment latency, location ingest rate, notification processing, Redis metrics if used.
- Optimize in order: indexes/queries → pagination/selection → caching → async processing → native service extraction → benchmark.
- Location writes are the likely high-volume path; batch/bulk ingest or a dedicated worker may be needed only after measurement.
- Assignment/accept/trip transitions use row locks; evaluate lock contention under concurrent dispatch.
- Avoid premature native services; a DB index or query change often solves the problem.

---

## 13. Risks of unnecessary service separation

- Distributed transactions and consistency complexity without distributed transactions.
- Network failures, timeouts, retries, duplicate delivery, and idempotency burdens.
- More deployables, observability, secrets, and on-call surface.
- Slower local development/testing and harder debugging.
- Data ownership ambiguity and duplicate writes.
- Cost/operational overhead not justified by MVP scale.

Recommendation: stay a modular monolith with clear internal boundaries; extract only with a measured requirement, a contract, data ownership rules, and operational capability.

---

## 14. Conclusion

Python/Django/DRF + PostgreSQL/Supabase is the correct primary architecture for the current MVP. C++ and Rust are conditional, evidence-gated options, not default components. Redis is optional and must not hold authoritative data. The next engineering work is business-rule confirmation, live schema/auth verification, missing MVP workflows, and load/security testing — not adding languages or services for their own sake.