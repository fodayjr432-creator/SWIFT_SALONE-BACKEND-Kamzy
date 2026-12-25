# Deployment and Operations Guide

**Product:** Swift Salone (TINKAX BILTƐK)  
**Status:** Not yet production-ready (live database verification, RLS testing, and provider integration still required).

## 1. Environment configuration

Copy `.env.example` to `.env` and supply real values. `.env` is excluded from Git (`.gitignore`).

Required variables:

| Variable | Purpose | Example |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django secret (must not be empty or start with `replace_with_`) | randomly generated |
| `DEBUG` | `True`/`False`; must be `False` in production | `False` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `api.swift-salone.example` |
| `DATABASE_URL` | PostgreSQL/Supabase connection URL (sslmode require) | `postgres://user:pass@host:5432/db?sslmode=require` |
| `SUPABASE_URL` | Supabase project URL | `https://proj.supabase.co` |
| `SUPABASE_JWKS_URL` | Supabase JWKS endpoint | `{SUPABASE_URL}/auth/v1/keys` |
| `SUPABASE_JWT_ISSUER` | Supabase JWT issuer | `{SUPABASE_URL}/auth/v1` |
| `SUPABASE_JWT_AUDIENCE` | JWT audience (default `authenticated`) | `authenticated` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend origins | `https://app.swift-salone.example` |

Never commit `.env`. Never place Supabase service-role keys in `.env` or frontend builds.

## 2. Running locally

```sh
py -3 -m pip install -r requirements.txt
# copy .env.example to .env and fill placeholders
py -3 manage.py check
py -3 -m pytest
```

## 3. Safe deployment checklist

- [ ] `DEBUG=False` and explicit `ALLOWED_HOSTS` (production settings).
- [ ] `DATABASE_URL` points to a verified PostgreSQL/Supabase database.
- [ ] `DJANGO_SECRET_KEY` is unique and randomly generated.
- [ ] Schema diff confirmed between live database and `docs/database-schema.md`.
- [ ] RLS policies and grants verified for customer/driver/company isolation.
- [ ] `SECRET_KEY` not in `replace_with_*` form.
- [ ] HTTPS enforced (`SECURE_SSL_REDIRECT`, secure cookies, `SECURE_PROXY_SSL_HEADER` behind proxy).
- [ ] CORS limited to approved frontend origins.
- [ ] `.env` excluded from version control.
- [ ] No credentials in logs or API responses.
- [ ] Database backup and restore procedure tested.
- [ ] `manage.py check` passes; test suite passes against a test database.

## 4. Database

- All Django models are `managed = False`; Django does not own the schema.
- Do NOT run `makemigrations`/`migrate` against a live database without explicit review and approval.
- Do not drop, truncate, or reset tables.
- For schema changes, use versioned Supabase SQL reviewed separately; apply Django migrations only in controlled environments.
- Back up the database before any schema or data change.

## 5. Monitoring and logging

- Health check: `GET /api/v1/health/` returns `{"status": "ok"}`.
- Auth status: `GET /api/v1/auth-status/` documents the auth scheme.
- Centralised exception handler returns generic errors; 500s do not leak stack traces.
- Configure structured application logging with secret redaction (not yet implemented).
- Add request tracing / correlation IDs (documented convention, not yet implemented).
- Set up error tracking and uptime monitoring via the deployment platform.

## 6. Backup and disaster recovery

- Schedule regular PostgreSQL/Supabase backups.
- Test restore procedure on a non-production environment.
- Document recovery point objective (RPO) and recovery time objective (RTO) with the database owner.

## 7. What remains before production

- Live Supabase JWT verification test.
- RLS/grants verification.
- Payment provider integration and callback verification.
- Business rules confirmed (commission, refunds, cancellation, roles).
- Database-backed test suite run against a test database.
- Penetration/security review.
