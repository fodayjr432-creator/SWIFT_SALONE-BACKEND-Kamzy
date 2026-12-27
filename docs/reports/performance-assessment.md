# Performance Assessment — Swift Salone

**Status:** No baseline/load/profiling results were produced. This document defines the assessment method, current code characteristics, optimization order, and gates for C++/Rust/Redis. No latency/capacity improvement is claimed.

## 1. Objectives

- Establish realistic baselines for booking creation, assignment, trip transitions, delivery workflows, cash settlement/refunds, location ingest, notifications, and list endpoints.
- Identify bottlenecks (DB, network, app, external provider) before optimizing.
- Validate that any change produces a measurable improvement without regressions in correctness/security.
- Decide whether Redis/caching/async/native services are justified.

## 2. Current code characteristics (from review)

- Modular monolith; stateless app; PostgreSQL/Supabase authoritative.
- Pagination default 25 (driver assignments plain list by default with opt-in pagination); ordering added to booking/trip lists.
- `select_related`/`prefetch_related` on booking/trip/delivery reads; assignment prefetch.
- Row locks (`select_for_update`) and status guards on assignment accept, trip start/complete/cancel, booking cancel/assign, delivery transitions, cash settlement, refunds.
- Cash settlement creates payment + transaction + audit + notification in a transaction; notification creation is separate/best-effort after.
- Location writes are individual INSERTs; no batching/queue/Redis pipeline.
- Notifications are created synchronously after business commit (best-effort), which can add latency to request responses.
- No Redis/C++/Rust; no async worker queue.
- Index availability/throughput not measured; live schema constraints/indexes unverified.

## 3. Suggested workload/benchmark matrix

Use synthetic and, later, anonymized production-like data (never production secrets/PII without approval):

| Workflow | Metrics | Concurrency |
|---|---|---|
| Booking create (with stops) + notification/audit | p50/p95/p99 latency, throughput, DB time, errors | 1, 10, 50, 100 concurrent |
| Booking assign/driver accept | lock wait, transition latency, duplicate rejection | concurrent accept |
| Trip start/complete/cancel | latency, lock contention, history writes | concurrent dispatch |
| Delivery assign/pickup/transit/deliver + proof | latency, DB writes | concurrent deliveries |
| Cash settlement + idempotency/retry | latency, duplicate behavior, DB transactions | concurrent same/different keys |
| Refund request/over-refund | latency, validation | concurrent |
| Location ingest | inserts/sec, p95, DB write amplification | 100–1000 msg/s (synthetic) |
| Notifications list/unread/mark read | latency, pagination | read-heavy |
| Fleet/vehicle/assignment reads | latency, org scoping | read-heavy |
| Notification creation under booking/trip load | added request latency | mixed |

Tools: k6/locust/autocannon (HTTP), Django debug toolbars/query logging sparingly, `EXPLAIN ANALYZE`/pg_stat_statements, Redis metrics if used, APM/traces. Warm-up, realistic payloads, fixed dataset, repeat runs, record environment/DB/pool/load.

## 4. Baseline status

- Not run: no load test, profiling, or benchmark was performed in this workspace.
- Therefore: no "before/after" numbers, no capacity estimate, and no native-service justification.

## 5. Optimization order (evidence-based)

1. **Correctness/security first** (locks/scope/validation), then measure.
2. **Database**: verify indexes on `booking_assignments(booking,status,driver)`, `trips(booking,driver,status)`, `delivery_requests(booking,status)`, `payments(booking,status,idempotency_key)`, `notifications(user,status,created_at)`, `driver_location_updates(driver,captured_at)`, `driver_vehicle_assignments(driver/vehicle,unassigned_at)`, `audit(entity_type,entity_id,created_at)`. Use `EXPLAIN ANALYZE`; add indexes only with write-cost analysis.
3. **Queries/selection**: pagination, limiting, avoiding N+1, selecting needed columns, prefetch strategy.
4. **Caching**: cache immutable/derived data (company/vehicle reference, static templates) with TTL/invalidation; measure hit rate and DB load. Do not cache authoritative mutable state without invalidation.
5. **Asynchronous processing**: move notification/email/SMS/analytics to a worker/outbox if synchronous latency is dominated by external/notification work. Preserve transactional consistency and retries.
6. **Location ingest**: batch/bulk inserts or a dedicated ingestion path if write throughput demands; keep validation/ownership and DB durability.
7. **Native services (C++/Rust)**: only after 1–6 show a CPU/throughput bottleneck that DB/query/cache/async cannot solve. Define the contract, benchmark before/after, and document measurable improvement. No extraction for its own sake.
8. **Redis**: only for measured cache/rate-limit/queue/realtime need, with failure behavior (see `docs/database/redis.md`).

## 6. Scaling considerations

- Horizontal app scaling behind a load balancer; shared DB; watch connection pooling/limits.
- DB is the likely primary bottleneck for write-heavy transitions; use transactions/locks judiciously.
- Location and notification volume are the main scaling candidates; no data yet.
- File uploads/storage (when added) should be offloaded to object storage, not Django request/response.
- Provider latency (payment/SMS/push) must be isolated/timeout/retried; do not hold DB transactions across external calls.

## 7. Decision gates

- C++: profiled hot path + measured CPU, DB/query/cache/async insufficient, benchmark plan, contract/tests/deploy.
- Rust: measured concurrency/throughput/memory-safety need, benchmark, contract/tests/deploy.
- Redis: measured cache/rate/queue/realtime need, failure/recovery design, benchmark, ops ownership.
- If a DB index/query fixes the issue, do that instead.

## 8. Deliverables after assessment

- Baseline report (workloads, environment, results, bottlenecks).
- Change request with expected impact and rollback.
- Before/after benchmark and regression/security test results.
- Updated architecture/performance/security docs and readiness status.

Until then: **performance readiness not assessed**; no optimization service has been introduced.