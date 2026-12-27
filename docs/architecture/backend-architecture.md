# Backend Architecture Document

**Product:** Swift Salone (TINKAX BILTƐK)  
**Architecture style:** Modular monolith (Django + Django REST Framework)  
**Database:** PostgreSQL / Supabase (schema owned externally; Django models `managed = False`)  
**Auth:** Supabase Auth (credential lifecycle) + Django JWT validation layer

**Proprietary notice:** Copyright © 2026 TINKAX BILTƐK. All Rights Reserved. Swift Salone Backend is proprietary and confidential. This proprietary license applies only to original TINKAX BILTƐK components; third-party software remains under its own license. See `LICENSE`, `COPYRIGHT`, `NOTICE`, and `THIRD_PARTY_LICENSES.md`. Proposed for legal review; confirm exact legal name, year, contributor assignments, and third-party compatibility before final use.

## 1. Goals

- Shared, secure backend for all five Swift Salone applications (customer, driver, admin/dispatch, fleet, business/delivery).
- Explicit validation and audit for high-risk operations.
- Clear separation between database integrity (PostgreSQL/Supabase + RLS) and application orchestration (Django).
- Preserve existing working functionality; avoid unnecessary rewrites.

## 2. Module layout (`apps/`)

| App | Responsibility | API layer |
|---|---|---|
| `accounts` | Identity profiles linked to Supabase `auth.users` | None (model only) |
| `organizations` | Transport companies, company membership, roles | None (model only) |
| `customers` | Customer profiles and address book | ViewSet + serializers (mounted `/api/v1/customers/`) |
| `drivers` | Driver profiles, assignments, dashboard | ViewSet + serializers (mounted `/api/v1/drivers/`) |
| `vehicles` | Fleet vehicles, driver-vehicle assignment | None (model only) |
| `bookings` | Booking lifecycle, stops, assignments | ViewSet + serializers (mounted `/api/v1/bookings/`) |
| `trips` | Trip execution, status history, start/complete | ViewSet + serializers (mounted `/api/v1/trips/`) |
| `deliveries` | Delivery requests, items, proof | ViewSet + serializers (mounted `/api/v1/deliveries/`) |
| `payments` | Payment methods, payments, transactions, refunds | None (model only) |
| `notifications` | User notifications | None (model only) |
| `location_tracking` | Driver location updates | None (model only) |
| `audit` | Audit log | None (model only) |

## 3. Layer responsibilities

- **Models:** database representation and essential behaviour (unmanaged; no schema ownership).
- **Serializers:** input validation and API representation; explicit fields only (mass-assignment protection).
- **Views:** HTTP handling, queryset scoping by ownership/organisation, action endpoints.
- **Permissions:** authorization (authentication + role/organisation/ownership checks).
- **Authentication:** `SupabaseAuthentication` verifies Supabase JWT signature/issuer/audience/expiry and resolves `public.users`.
- **Exception handling:** centralised structured error responses; no stack traces in production.
- **Tasks / background processing:** none configured yet (Celery/Redis decision pending).
- **Tests:** pytest + pytest-django; database access opt-in (no live DB credentials in workspace).

## 4. Security boundaries

- Token identity derived from verified Supabase JWT `sub` claim; never from client-supplied IDs.
- Object-level queryset scoping prevents cross-user/cross-organisation access.
- Role checks use `CompanyUser.company_role` (`owner`, `manager`, `dispatcher`, `staff`).
- `production.py`: HTTPS redirect, secure cookies, `SECURE_PROXY_SSL_HEADER`.
- CORS restricted to configured origins; throttling on auth-sensitive endpoints.
- Secrets via environment variables only; `.env` excluded from Git; `.env.example` placeholders only.

## 5. Infrastructure responsibilities

| Layer | Owner | Notes |
|---|---|---|
| Credential lifecycle | Supabase Auth | Django does not store passwords |
| JWT signing keys | Supabase | Django validates via JWKS |
| Database schema | Supabase/PostgreSQL | Django `managed = False`; no migrations |
| RLS / grants | Supabase | Must be verified against roles |
| Application host | Deployment platform | WSGI/ASGI; `config.wsgi`/`config.asgi` |
| Secrets | Environment / secrets manager | Never in repo |

## 6. API versioning

All endpoints mounted under `/api/v1/`. drf-spectacular OpenAPI schema at `/api/v1/schema/`. Breaking changes to be released under `/api/v2/`.

## 7. Known gaps

- No background task processor (notifications, retries).
- No file-upload endpoint (delivery evidence stored as `storage_path` string only).
- No administration/dispatch, fleet, or business API layers.
- No payment provider integration.
- No WebSocket/realtime transport.
