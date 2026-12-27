# Redis Design and Usage — Swift Salone

**Current state:** Redis is not installed, configured, or used. No booking, payment, trip, audit, or notification record depends on Redis. This document defines the intended role and failure behavior if Redis is introduced.

## 1. Principles

- PostgreSQL/Supabase is the system of record for all business and financial data.
- Redis may cache, temporarily store, rate-limit, queue, or fan out ephemeral data.
- Redis must not be the only record for bookings, payments, trips, refunds, audits, or driver-vehicle assignments.
- Every key has an owner, purpose, TTL/eviction policy, invalidation rule, and recovery behavior.
- Failures must be explicit per use case: fail-open for cache reads, fail-closed for sensitive rate limiting, outbox/retry for critical work.

## 2. Candidate uses

| Use | Data | TTL/eviction | Persistence | Failure behavior |
|---|---|---|---|---|
| Cache | Reference/static data, derived location/ETA snippets | Short TTL (e.g., 30–300s); refresh/stale policy | Optional (cache is rebuildable) | Serve stale within policy or read DB; request continues |
| Distributed rate limiting | Counter keys per client/route/endpoint | Fixed window/sliding window TTL | None (acceptable reset on restart if policy allows) | Fail-closed for abuse-sensitive writes; fail-open for read-only where policy allows |
| Temporary dispatch/assignment state | Offer/accept locks, short-lived coordination | Seconds–minutes | None/optional | DB remains authoritative; locks expire; reconcile |
| Background queue | Notification/email/SMS/analytics jobs | Until ack | Required if jobs are critical (outbox in PG + durable broker) | Retry/backoff, dead-letter; do not lose critical events |
| Pub/Sub or Streams | Ephemeral fan-out/location events | Message TTL/stream max length | Optional/stream persistence if needed | Reconnect/resubscribe; duplicate/out-of-order handling; no critical state reliance |

## 3. Key naming and conventions

Suggested pattern:

```
swift:{environment}:{service}:{purpose}:{entity}:{id}:{variant}
```

Examples:

```
swift:prod:bookings:offer-lock:{booking_id}
swift:prod:cache:driver:{driver_id}:location:v1
swift:prod:rate:anon:{ip}:login:60
swift:prod:queue:notify:v1:{dedupe_key}
```

Rules:

- Lowercase, colon-separated, no PII in keys; use IDs/hashes.
- Prefix per environment/service to avoid collisions.
- Include schema/version in cache keys for safe invalidation.
- Do not store tokens, passwords, full PII, or payment data in Redis.

## 4. TTL/eviction and invalidation

- Set TTLs on all ephemeral keys; do not use unbounded growth.
- Cache invalidation: update/delete cache keys on the owning domain's write; use versions/tags if supported; accept short stale windows only where documented.
- Rate limits: window TTL; reset behavior documented.
- Locks: TTL plus owner/heartbeat/fencing to avoid stale locks; DB transactions/row locks remain authoritative.
- Queues: visibility timeout/ack/retry/dead-letter; dedupe by business key/idempotency key.

## 5. Queue/event design

- Prefer a transactional outbox in PostgreSQL for critical events; a worker publishes/consumes with idempotency.
- At-least-once delivery; consumers dedupe by event ID.
- Retries with exponential backoff/jitter; max attempts; dead-letter with monitoring/replay.
- Ordering: per-aggregate ordering where required; otherwise tolerate out-of-order with state guards.
- Notifications: external channels must be verified; template/audience/retention rules before production.

## 6. Security and operations

- AUTH, TLS, private network, no public exposure; separate logical DBs/pools per purpose.
- Memory policy/eviction (e.g., noeviction for queues, volatile TTL for caches as appropriate); monitor memory/evictions.
- Persistence: AOF/RDB and replication if queue/event durability is required; document loss for ephemeral data.
- Monitoring: connectivity, latency, memory, evicted keys, queue depth/latency/failures, dead letters.
- Backups/restore: restore drills; queue replay only with idempotency.
- Deployment: managed Redis or container with resource limits; startup/shutdown; connection pooling; TLS.

## 7. Failure behavior (summary)

- Redis down for cache: serve stale/read DB; avoid cascading failures.
- Redis down for rate limiting: apply documented per-endpoint policy (fail-closed for sensitive writes).
- Redis down for queue: buffer critical work in DB outbox; retry when available; never fake payment/trip completion.
- Redis down for locks: rely on DB row locks/transactions; reject/coordinate rather than risk double assignment.
- Split brain/partition: use fencing/TTL; DB as arbiter for authoritative state.

## 8. Testing if adopted

- Cache invalidation on writes; TTL expiry; stale-window behavior.
- Queue enqueue/ack/retry/dead-letter; duplicate event idempotency; out-of-order handling.
- Rate-limit windows and fail-open/fail-closed policies.
- Redis outage/restart/partition tests; verification that payments/bookings/trips remain intact in PostgreSQL.
- Load tests for throughput/latency; benchmark before/after.

## 9. Decision gate

Adopt Redis only with a measured need (e.g., cache hit rate, distributed rate limiting, queue throughput, realtime fan-out), a documented contract, this failure model, operational ownership, and tests. Otherwise keep the monolith with PostgreSQL/DRF throttling.