# Security Audit Report

**Product:** Swift Salone (TINKAX BILTƐK)  
**Scope:** Django REST Framework backend source code and configuration.  
**Credentials:** No actual credentials appear in this report. No credentials were found in tracked source files.

## 1. Secrets and credential handling

### Findings (none critical in current tree)

- No hardcoded passwords, database credentials, Supabase service-role/secret keys, JWT signing secrets, API keys, payment provider credentials, or private tokens found in source, configuration, or documentation.
- `config/settings/base.py` rejects empty `DJANGO_SECRET_KEY` and values starting with `replace_with_`.
- `.env` and `.env.*` are excluded from Git via `.gitignore`.
- `.env.example` was added containing placeholder values only (no real secrets).

### Requirements going forward

- Never commit `.env` or any file containing real credentials.
- Never log access tokens, refresh tokens, passwords, or payment credentials.
- Never return private credentials through API responses.
- Never embed Supabase service-role credentials in frontend (Flutter/React) builds.
- Rotate any credential that may have existed in earlier Git history (current tree clean; history not inspected because git is unavailable in this workspace).

## 2. Authentication

### Mechanism

- Supabase Auth owns the credential lifecycle; Django validates bearer access tokens.
- `SupabaseAuthentication` (`apps/common/authentication.py`):
  - Requires `Authorization: Bearer <token>`.
  - Decodes unverified to check `sub` claim presence.
  - Verifies signature via Supabase JWKS endpoint (`SUPABASE_JWKS_URL`).
  - Validates `exp`, `sub`, `aud`, `iss` (required claims).
  - Validates audience (`SUPABASE_JWT_AUDIENCE`, default `authenticated`) and issuer (`SUPABASE_JWT_ISSUER`).
  - Resolves `auth_user_id` (UUID from `sub`) to `public.users` via `UserProfile`.
  - Rejects suspended/closed accounts.
- REST Framework default authentication is `SupabaseAuthentication` only.

### Gaps / unverified

- JWT signature verification has NOT been tested against a live Supabase project (no `SUPABASE_URL`/JWKS credentials available).
- Tokens are not checked for revocation (Supabase revocation list) — depends on JWT expiry.
- `algorithms=["HS256", "RS256"]` in the unverified decode step; Supabase uses RS256. The unverified step does not trust the result, only reads `sub`.

### Status

Implemented but not verified against live Supabase.

## 3. Authorization and role-based access

### Permission classes (`apps/common/permissions.py`)

| Permission | Check | Status |
|---|---|---|
| `IsSupabaseAuthenticated` | authenticated + profile present | OK |
| `IsActiveAccount` | `account_status == "active"` | OK |
| `IsCustomer` | `profile.customer_profile` exists | OK |
| `IsDriver` | `profile.driver_profile` exists | OK |
| `IsCompanyMember` | `profile.company_users.exists()` | OK |
| `IsFleetManager` | `company_role == "manager"` | Fixed (was invalid `role="fleet_manager"`) |
| `IsBusinessUser` | `company_role == "owner"` | Fixed (was invalid `role="business_user"`); schema lacks `business_user` role |
| `IsAdmin` | `company_role == "owner"` | Fixed (was invalid `role="admin"`); schema lacks platform-admin role |

### Object-level filtering

- `BookingViewSet.get_queryset`: customers see only their own bookings.
- `CustomerAddressViewSet.get_queryset`/`perform_create`: scoped to customer profile.
- `DriverDashboardViewSet`: assignments filtered to the driver.
- `TripViewSet.get_queryset`: drivers see own trips; customers see trips via their bookings.
- `DeliveryRequestViewSet.get_queryset`: scoped to the customer's bookings; create validates booking ownership.

### Gaps

- `business_user` and `admin` roles do not exist in `CompanyUser.company_role` choices (`owner`, `manager`, `dispatcher`, `staff`). Platform-admin and business-customer authorization require product confirmation and possibly schema changes.
- No object-level permission on fleet/vehicle/org resources (those apps have no API layer yet).
- Frontend button-hiding is not relied upon; all sensitive operations verify authorization in the backend.

## 4. API security

- Input validation via DRF serializers; mass assignment mitigated by explicit serializer fields and `read_only_fields`.
- `id`, `booking_reference`, `customer`, `status`, fares, `currency`, timestamps are read-only where appropriate.
- Rate limiting: `AnonRateThrottle` 60/min, `UserRateThrottle` 120/min.
- Pagination: `PageNumberPagination`, page size 25, on list endpoints.
- CORS: `CORS_ALLOWED_ORIGINS` from environment (default localhost:3000).
- `production.py`: `SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SECURE_PROXY_SSL_HEADER`.
- Centralised exception handler returns generic error structure; 500 errors return "Internal server error" without stack traces.
- No request-size limit configured (recommend `DATA_UPLOAD_MAX_MEMORY_SIZE` and `FILE_UPLOAD_MAX_MEMORY_SIZE`).
- No file-upload endpoints exist yet; `DeliveryProof.storage_path` stores a path string only (no direct file upload handling).

## 5. Data privacy

- Personal data: customer name/phone/email/DOB, driver identity/documents, contact details, vehicle records, live location, payment references.
- Access restricted by authentication + ownership/organisation scoping.
- No private location history exposed to unauthorized users (location model exists but no API layer).
- No retention policy implemented (outstanding).
- Audit trail: `AuditLog` model exists but no API layer and no automatic audit-event emission.

## 6. Remaining risks

1. Live Supabase JWT verification untested.
2. RLS/grants untested.
3. `business_user`/`admin` role semantics unconfirmed.
4. No secret redaction in logs.
5. No rate-limit differentiation for sensitive endpoints (e.g., payment initiation).
6. No file-upload security validation (no upload endpoint yet).
7. Credentials must never be added to `.env` or committed.
