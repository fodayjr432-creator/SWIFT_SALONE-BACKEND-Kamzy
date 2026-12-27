# Business Customer and Delivery (existing) — Non-Functional Requirements

## Performance

- p95 API targets to be established by load testing (no current baseline).
- List endpoints paginate (default 25, max 100 where configured).
- Location writes are high-volume; batch/queue only after measurement.

## Security and privacy

- Supabase JWT authentication; active-account and role checks.
- Object-level/org isolation; no cross-user/cross-org data.
- Read-only server-owned fields; no mass assignment.
- Structured errors; no secrets/stack traces to clients.
- File/proof handling pending upload validation and storage policies.

## Availability and reliability

- PostgreSQL is authoritative; transactions/row locks for critical transitions.
- Notification creation is best-effort after business commit (logged on failure).
- Health/readiness endpoints exist; production monitoring/alerting pending.
- Graceful shutdown/retry behavior for future async workers.

## Compatibility and maintainability

- Django 5.2/DRF, Python 3.11, PostgreSQL/Supabase.
- `/api/v1/` versioning and compatibility aliases retained.
- Modular domain boundaries; no unnecessary distributed services.
- OpenAPI/Spectacular schema available; documentation updated per phase.

## Observability

- Logs/errors, audit writes for key actions.
- Required additions: metrics, tracing, alerting, log redaction, queue/worker metrics.

## Testability

- DB-backed pytest/TestCase suite; permission/serializer/authentication tests.
- Live provider/JWKS/RLS/load tests remain outstanding.
