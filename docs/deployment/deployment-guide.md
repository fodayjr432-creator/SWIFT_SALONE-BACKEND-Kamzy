# Deployment and Configuration Guide — Swift Salone

**Status:** Documentation only. No production deployment was performed. No automatic deploy is configured.

## 1. Topology

```
Clients (Customer/Driver/Fleet/Notification/Delivery portals)
  | HTTPS, Supabase JWT
  v
Load balancer / reverse proxy (TLS, WAF/rate limits)
  |
Django/DRF app instances (stateless; gunicorn/uWSGI or container)
  |
PostgreSQL/Supabase (primary, backups, pooling)
  |
Redis (optional, private) / workers (optional)
```

C++/Rust services: not deployed. If added later, they run as separate services/containers with health checks, resource limits, versioned contracts, and rollout/rollback.

## 2. Prerequisites

- Python 3.11, Django 5.2, DRF, psycopg, dependencies in `requirements.txt`.
- PostgreSQL/Supabase database and schema owned externally; Supabase project/URL/JWKS/issuer/audience.
- Secret manager/env vars; no secrets in git.
- (If Redis) managed/private Redis with AUTH/TLS.
- (If C++/Rust) build pipeline/artifacts and runtime environment.

## 3. Environment variables

Documented in `.env.example`; provide real values via the platform/secret manager:

- `DJANGO_SECRET_KEY` — unique, strong, rotated per environment; never in frontend.
- `DATABASE_URL` — PostgreSQL/Supabase connection with TLS; least-privilege app role.
- `SUPABASE_URL`, `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`.
- `CORS_ALLOWED_ORIGINS` — explicit HTTPS origins.
- `DEBUG` — false in production.
- `ALLOWED_HOSTS` / CSRF trusted origins.
- Redis (if used): URL, TLS, AUTH, pool/maxmemory/DB selection.
- Provider keys (when integrated): secret manager; never client-side.
- Logging/metrics/tracing config.

Do not commit `.env`. Validate config at startup and fail closed if required values are missing.

## 4. Configuration/security settings

- `DEBUG=False`; secure HTTPS/HSTS; secure cookies; appropriate `SECURE_PROXY_SSL_HEADER`.
- CORS allowlist; no wildcard with credentials.
- Trusted hosts/CSRF origins.
- DB: TLS, least-privilege app role, no superrole in app; RLS/grants per Supabase policy.
- Rate limiting: global plus endpoint-specific for payments/refunds/assignment/location; tune with load data.
- Logging: no tokens/passwords/payment credentials; redact; structured logs.
- File upload (when added): size/MIME/type validation, storage isolation, signed URLs, scanning.

## 5. Deployment order and dependencies

1. Provision/validate PostgreSQL schema, backups, roles, RLS/grants (external owner).
2. Deploy/rotate secrets and configuration.
3. Deploy Redis (if used) with security/persistence; verify connectivity.
4. Deploy Django app instances behind the load balancer; health/readiness checks.
5. Run any required one-time schema/data tasks via the approved external migration/rollback process (not Django migrations for unmanaged domain models).
6. Verify smoke tests: health/ready, auth, one booking create/cancel, one delivery action, one cash settlement idempotency, notification creation/read, fleet isolation.
7. Monitor errors/latency/DB/queue; keep previous artifact for rollback.

Rollback:

- Application: redeploy previous artifact; migrations are external and must have a tested forward/backward plan.
- Schema: restore from backup/migration rollback only with approval; never destructive production operations without a plan.
- Redis: flush/restore per design; authoritative data remains in PostgreSQL; queues may need replay with idempotency.
- Provider: do not mark payments complete without provider reconciliation; hold/alert.

## 6. Startup/shutdown

- Startup: validate settings/DB/Redis connectivity; run health checks; readiness only when dependencies are usable.
- Shutdown: graceful drain in-flight requests; close DB/Redis connections; stop workers after queues drain/ack; avoid losing critical jobs (outbox/retry).

## 7. Database operations

- Models are unmanaged; Django does not run DDL in production.
- Use reviewed versioned SQL/migrations from the schema owner; backup before changes; test restore; verify constraints/indexes/RLS/grants.
- `makemigrations --check` can detect model drift but is not a substitute for external schema review.
- Never drop/truncate production tables. Use expand/contract migrations for renames/type changes.

## 8. Container/orchestration (optional)

- Dockerfile/Compose for reproducible local dev only if adopted.
- Production: managed container/VM platform, non-root user, read-only filesystem where possible, resource limits, health probes, log aggregation, secrets injection.
- Do not add unnecessary orchestration for the MVP.

## 9. Observability

- Health/readiness endpoints; structured logs; request metrics (latency/status/rate); DB pool/queries; Redis metrics if used; queue depth/errors; alerts on 5xx, latency, DB unavailability, payment/refund anomalies, notification failures.
- Trace IDs/correlation IDs; no secrets/PII in logs.

## 10. Validation before production

- Full suite with `RUN_DB_TESTS=1` on a restored test schema.
- Live Supabase JWT/JWKS and RLS/grants verification.
- Provider callback/signature tests (when integrated).
- Load/soak/failover/rollback drills.
- Security review/secrets scan.
- Business-rule sign-off for pricing/refunds/cancellation/verification.

## 11. MVP deployment recommendation

One stateless Django deployment behind a load balancer + managed PostgreSQL/Supabase. Add Redis/workers only when the use case and failure model are approved. Do not deploy automatically; require explicit approval and a rollback plan.