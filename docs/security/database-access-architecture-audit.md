# Database Access Architecture Audit

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Executive Summary

The Swift Salone backend uses a **single-database-identity architecture**: Django connects to the Supabase PostgreSQL pooler as the `postgres` role, which owns all application tables and holds `BYPASSRLS`. All database access flows through Django ORM; there is **no direct client-side Supabase database access** required by the current implementation. Frontend clients communicate exclusively through Django REST Framework APIs, authenticated via Supabase-issued JWTs verified by Django.

This architecture means:
- RLS policies exist on tables but **do not protect against the Django application identity** (which bypasses RLS).
- Row-level data isolation is enforced entirely in **Django application code** (permission classes, queryset filtering), not in PostgreSQL.
- `anon` and `authenticated` PostgreSQL roles have **no CRUD privileges** on application tables — only REFERENCES/TRIGGER/TRUNCATE.
- No additional application database role is currently needed, but a least-privilege dedicated role is recommended for future defense-in-depth.

---

## 2. Database Access Path Inventory

| Access Path | Identity | Required Privileges | Security Boundary | Notes |
|-------------|----------|-------------------|-------------------|-------|
| Django ORM → application tables | `postgres` (via DATABASE_URL pooler) | Full CRUD (owner, BYPASSRLS) | Django permission classes + queryset filtering | Django owns all `public.*` tables. RLS bypassed. |
| Django ORM → `auth.*` tables | `postgres` | Full CRUD | None (Supabase-managed) | Supabase Auth schema; Django does not read/write these. |
| Django ORM → Supabase reporting views | `postgres` | SELECT | Django admin views | Read-only reporting views in `reporting.*` schema. |
| Supabase client (anon key) → DB tables | `anon` | None (no CRUD grants) | Not applicable | Frontend does not access DB directly. |
| Supabase client (authenticated key) → DB tables | `authenticated` | None (no CRUD grants) | Not applicable | Frontend does not access DB directly. |
| Supabase service-role key → DB tables | `service_role` | Full CRUD | Backend only | Used only in setup endpoint for Supabase Auth user provisioning. Not used for table access. |
| Django management commands → DB | `postgres` | Full CRUD | Local only | `check_config`, `migrate`, etc. |

**Conclusion:** No direct client-side Supabase database access is required or implemented. All data access is mediated by Django.

---

## 3. Access Architecture Decision

### Recommended: Django-mediated access only

The current architecture is sound for a Django-first backend:
1. Frontend → Django REST API (Supabase JWT auth)
2. Django → PostgreSQL (as `postgres`, via ORM)
3. Authorization enforced in Django (permission classes, filters)

No changes are required to enable direct client-side database access, and none should be introduced without explicit product requirements.

### Optional future enhancement: Dedicated application role

If defense-in-depth is desired, create a dedicated PostgreSQL role (e.g., `swift_salone_app`) with:
- Ownership or CRUD grants only on tables Django actually uses
- `BYPASSRLS` **not** granted (rely on RLS + application filtering)
- No access to `auth.*`, `vault.*`, or other Supabase internal schemas

This is **not required** for the current architecture and is documented as a future option.

---

## 4. Files Inspected

- `config/settings/base.py` — DATABASES configuration, DATABASE_URL parsing
- `config/settings/production.py` — production DB settings (CONN_MAX_AGE, CONN_HEALTH_CHECKS)
- `apps/common/authentication.py` — Supabase JWT verification
- `apps/common/permissions.py` — Django permission classes
- All 15 app `models.py` files — table names, ownership, `managed=False`
- Live Supabase PostgreSQL — read-only role and privilege inspection

---

## 5. Evidence

- Django connects as `postgres` (confirmed via `current_user`, `session_user`)
- `postgres` has `BYPASSRLS: True`, `rolsuper: False`, `rolcanlogin: True`, `rolcreaterole: True`, `rolcreatedb: True`, `rolreplication: True`
- `postgres` owns all 37 tables across schemas including all 22 `public.*` application tables
- `anon` and `authenticated` roles have only REFERENCES/TRIGGER/TRUNCATE on application tables (no SELECT/INSERT/UPDATE/DELETE)
- RLS is ENABLED on all key tables but has ZERO policies and FORCED=False
- No `TEST` key in DATABASES configuration — no isolated test database defined
