# Swift Salone Backend — Developer Handoff Guide

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Audience:** Backend engineers maintaining or extending the shared platform for the five Swift Salone applications.

## 1. What Swift Salone is

Swift Salone is a commercial transportation and logistics platform intended for nationwide operation in Sierra Leone. It serves customers, drivers, fleet operators, business customers, and the platform's administrative and dispatch teams through **five applications** that share one Django REST Framework backend:

1. Customer Mobile Application
2. Driver Mobile Application
3. Administration & Dispatch Web Portal
4. Fleet Management Web Portal
5. Business Customer & Delivery Web Portal

This backend is **one shared platform**, not five independent backends.

## 2. Why one backend serves five applications

All five applications communicate with the same versioned, secure APIs under `/api/v1/`. Shared business-domain modules (bookings, trips, payments, authentication, organisations, vehicles, deliveries, notifications, location tracking, audit) contain the reusable business logic. Each application exposes only the operations it is authorized to perform through its own API surface and permissions.

## 3. How the backend is organised

```
SWIFT_SALONE-BACKEND-Kamzy/
├── config/              # Django project settings, URLs, WSGI/ASGI
├── api/v1/              # Versioned API URL router + OpenAPI schema
├── apps/
│   ├── accounts/        # Identity profiles (Supabase auth_user_id -> public.users)
│   ├── common/          # Auth, permissions, exception handler, health views
│   ├── customers/       # Customer profiles + addresses
│   ├── drivers/         # Driver profiles, assignments dashboard
│   ├── vehicles/        # Vehicles, driver-vehicle assignments
│   ├── organizations/   # Transport companies, company membership, roles
│   ├── bookings/        # Booking lifecycle, stops, assignments
│   ├── trips/           # Trip execution, status history, start/complete
│   ├── deliveries/      # Delivery requests, items, proof
│   ├── payments/        # Payment methods, payments, transactions, refunds
│   ├── notifications/   # User notifications
│   ├── location_tracking/# Driver location updates
│   └── audit/           # Audit log
├── tests/               # Automated test suite
├── docs/                # Documentation (this directory)
├── manage.py
├── requirements.txt
├── pyproject.toml
└── .env.example         # Placeholder-only environment template
```

## 4. Where each application's APIs are documented

| Application | API reference | Workflows | Permissions | Overview |
|---|---|---|---|---|
| Customer Mobile | `docs/applications/customer-mobile/api-reference.md` | `.../workflows.md` | `.../permissions.md` | `.../overview.md` |
| Driver Mobile | `docs/applications/driver-mobile/api-reference.md` | `.../workflows.md` | `.../permissions.md` | `.../overview.md` |
| Administration & Dispatch | `docs/applications/administration-dispatch/api-reference.md` | `.../workflows.md` | `.../permissions.md` | `.../overview.md` |
| Fleet Management | `docs/applications/fleet-management/api-reference.md` | `.../workflows.md` | `.../permissions.md` | `.../overview.md` |
| Business Customer & Delivery | `docs/applications/business-delivery/api-reference.md` | `.../workflows.md` | `.../permissions.md` | `.../overview.md` |

The consolidated endpoint reference is at `docs/integrations/api-reference.md`.  
The integration status matrix is at `docs/integrations/integration-status.md`.

## 5. Where shared services are located

| Concern | Location |
|---|---|
| Authentication | `apps/common/authentication.py` (`SupabaseAuthentication`) |
| Permissions | `apps/common/permissions.py` |
| Exception handling | `apps/common/exception_handler.py` |
| Health / auth-status views | `apps/common/views.py` |
| API URLs | `api/v1/urls.py` + each `apps/*/urls.py` |
| Database models | `apps/*/models.py` (all unmanaged; schema owned by Supabase/PostgreSQL) |
| Migrations | None for domain models (schema owned externally). See `docs/database/migration-policy.md`. |

## 6. Where database documentation is located

- `docs/database/database-overview.md` — database strategy and ownership
- `docs/database/schema-documentation.md` — model-to-table mapping
- `docs/database/entity-relationships.md` — relationships and ER notes
- `docs/database/migration-policy.md` — migration rules (no destructive live migrations)

## 7. How authentication works

- Supabase Auth owns the credential lifecycle (signup, login, password reset).
- Django receives a Bearer JWT access token on `Authorization: Bearer <token>`.
- `SupabaseAuthentication` verifies signature (via Supabase JWKS), issuer, audience, expiry, and required claims (`sub`), then resolves `auth_user_id` (`sub`) to a row in `public.users`.
- Identity is derived only from verified token claims — never from client-supplied IDs.
- Rate limiting: anonymous 60/min, authenticated 120/min.

## 8. How to run the backend locally

1. Copy `.env.example` to `.env` and supply real values (placeholders only in `.env.example`; `.env` is gitignored).
2. Install dependencies: `py -3 -m pip install -r requirements.txt`
3. Required environment variables: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`, `CORS_ALLOWED_ORIGINS`.
4. Run Django system checks: `py -3 manage.py check`
5. Run tests: `py -3 -m pytest`
6. OpenAPI schema: `GET /api/v1/schema/` ; Swagger UI: `GET /api/v1/docs/`

## 9. How to run tests

`py -3 -m pytest` (from repo root, `DJANGO_SETTINGS_MODULE=config.settings.development`).

Database-backed integration tests require a provisioned PostgreSQL/Supabase test database and `DATABASE_URL`; they do not run against live production data. The suite runs without a live DB (33 tests pass).

## 10. How to add a new API endpoint safely

1. Choose the owning domain app (`apps/customers/`, `apps/drivers/`, etc.).
2. Add or extend the serializer in `apps/<app>/serializers/` with explicit fields only (no `__all__`) to prevent mass assignment.
3. Add the view/viewset in `apps/<app>/api/views.py`, scoping the queryset by ownership/organisation.
4. Add URL routes in `apps/<app>/urls.py` and mount under `/api/v1/` in `api/v1/urls.py`.
5. Apply the correct permission classes (authentication + role/object-level).
6. Add tests in `tests/` covering valid, invalid, unauthorized, and cross-tenant cases.
7. Run `py -3 manage.py check` and `py -3 -m pytest`.
8. Update the relevant application API reference under `docs/applications/` and `docs/integrations/api-reference.md`.

## 11. How to modify a shared module without breaking other applications

Shared modules: `apps/common/`, `apps/bookings/`, `apps/trips/`, `apps/payments/`, `apps/organizations/`, `apps/vehicles/`, `apps/deliveries/`, `apps/notifications/`, `apps/location_tracking/`, `apps/audit/`.

Before changing a shared component:

1. Read `docs/modules/module-dependencies.md` to see which modules depend on it.
2. Read `docs/integrations/integration-status.md` to see which applications consume it.
3. Produce a short impact assessment listing affected applications and endpoints.
4. Make only the necessary, backward-compatible change where practical.
5. Run tests for the target application **and** all affected shared modules and other applications.
6. Update documentation and the integration matrix if the contract changed.
7. Use a focused branch/commit; do not combine unrelated application changes.

Never rename or remove a shared database field because one frontend no longer uses it.

## 12. How to create and review database migrations

- All domain models are `managed = False`; Django does not own the production schema.
- The Supabase/PostgreSQL schema is owned externally. Do NOT run `makemigrations`/`migrate` against a live database without explicit review and approval.
- Never drop, truncate, or reset tables. Never run migrations against live production data.
- For schema changes, use versioned Supabase SQL reviewed separately; apply Django migrations only in controlled development environments.
- See `docs/database/migration-policy.md`.

## 13. How to update API documentation

- Endpoint changes: update `docs/integrations/api-reference.md` and the relevant `docs/applications/<app>/api-reference.md`.
- Status changes: update `docs/integrations/integration-status.md`.
- Convention changes: update `docs/integrations/api-standards.md`.
- Keep status labels accurate: Implemented and tested / Implemented but not fully tested / Partially implemented / Not implemented / Awaiting business-rule confirmation / Awaiting external integration.

## 14. How to follow the security requirements

- Never hardcode secrets; use environment variables or a secrets manager.
- Never commit `.env` or credentials (`.env` is gitignored).
- Never log or return access tokens, refresh tokens, passwords, or payment credentials.
- Never expose Supabase service-role keys to frontend applications or in builds.
- Validate Supabase JWT signature, issuer, audience, and expiry.
- Enforce object-level authorization; do not rely on frontend button-hiding.
- Return generic error responses; never leak stack traces or internal paths.
- See `docs/security/security-architecture.md` and `docs/security/security-audit.md`.

## 15. Collision prevention (five-application discipline)

See `docs/integrations/integration-status.md` for the integration matrix and `docs/modules/module-dependencies.md` for the dependency map.

Controls:
- **Shared-code protection:** identify every application depending on a shared component before changing it.
- **Application-specific changes:** make changes within the owning API layer/module.
- **Dependency documentation:** maintained in `docs/modules/module-dependencies.md`.
- **API contract protection:** shared endpoint changes include compatibility analysis.
- **Regression testing:** run tests for the target application and all affected applications/modules.
- **Database protection:** evaluate cross-application impact before any schema change.
- **Git discipline:** focused branches/commits per application; no uncontrolled combined modifications.

## 16. Current status summary

| Application | Status |
|---|---|
| Customer Mobile | Partially Ready |
| Driver Mobile | Partially Ready |
| Administration & Dispatch | Not Ready |
| Fleet Management | Not Ready |
| Business Customer & Delivery | Partially Ready |

`manage.py check`: 0 issues. `pytest`: 33 passed, 0 failed.

## 17. Outstanding items

See `docs/reports/outstanding-requirements.md` and `docs/reports/repair-completion-report.md`. Key blockers: live Supabase/PostgreSQL credentials, payment-provider selection, `business_user`/`admin` role confirmation, and database-backed integration tests.
