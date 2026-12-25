# Testing and Quality Assurance Report

**Product:** Swift Salone (TINKAX BILTƐK)  
**Test runner:** pytest 9.2.0 + pytest-django 4.14.0  
**Django:** 5.2.19  
**Python:** 3.11

## 1. Test execution results

| Metric | Value |
|---|---|
| Total tests | 33 |
| Passed | 33 |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |

Command: `pytest` (from repo root, with `DJANGO_SETTINGS_MODULE=config.settings.development`).  
`manage.py check`: 0 issues.

## 2. Test files

| File | Focus | Tests |
|---|---|---|
| `tests/test_serializers.py` | Booking create validation, read-only fields, delivery serializer field mapping, removed-field rejection, model `db_table`/managed meta | 14 |
| `tests/test_permissions.py` | Driver/customer/fleet-manager/business-user/admin/active-account/supabase-authenticated permission logic; booking read-only fares | 12 |
| `tests/test_authentication.py` | JWT header parsing (missing/malformed/missing-subject), invalid subject, no-header short-circuit | 7 |
| `tests/test_api_routes.py` | healthcheck and auth-status route smoke tests | 2 |
| `tests/test_api_integration.py` | (retained) placeholder — root not implemented | 1 |
| `tests/test_permissions.py` (original) | replaced with real assertions | — |

## 3. What the tests verify (meaningful behaviour)

- `BookingCreateSerializer` accepts valid ride bookings and rejects missing `service_type`/`pickup_address`/`destination_address` and invalid service types.
- `BookingSerializer` marks `id`, `booking_reference`, `customer`, `status`, `estimated_fare`, `final_fare`, `currency`, `created_at`, `updated_at` as read-only.
- Delivery serializers reference only fields that exist on `DeliveryItem`, `DeliveryProof`, `DeliveryRequest`; none reference the previously invalid `description`, `file_path`, `submitted_by`, `submitted_at`, `declared_value`, `currency`.
- `Booking._meta.db_table == "public.bookings"`; `Booking` is unmanaged.
- `IsDriver`/`IsCustomer` resolve via the correct reverse accessors (`driver_profile`, `customer_profile`).
- `IsFleetManager`/`IsBusinessUser`/`IsAdmin` use the `company_role` field (not the nonexistent `role` field).
- `IsActiveAccount` allows `active`, denies `suspended`.
- `IsSupabaseAuthenticated` requires a profile; denies `None`.
- `SupabaseAuthentication` returns `None` with no Authorization header; rejects non-Bearer and malformed headers; rejects tokens missing the `sub` claim; rejects invalid token subjects.

## 4. Limitations

- No database-backed integration tests could execute: no PostgreSQL/Supabase credentials or test database are available in the workspace, and tests must not run against live production data. The previous `conftest.py` forced a `db` fixture on every test; it was simplified so database access is opt-in.
- Supabase JWT signature verification is not exercised against a live JWKS endpoint (no credentials).
- RLS, grants, migrations against a real database, payment callbacks, and WebSocket/realtime behaviour are untested.
- `tests/test_api_integration.py` retains one placeholder assertion (`test_api_root_not_implemented`) because no API root view exists.

## 5. Tests not executed and why

| Test area | Reason |
|---|---|
| Booking/trip/delivery/payment CRUD against DB | No test database credentials |
| Supabase JWT live verification | No Supabase credentials/JWKS access |
| RLS / cross-organisation data isolation | No database access |
| Payment provider callbacks | No provider configured |
| Realtime / WebSocket / push | Not implemented |

## 6. Required before production sign-off

1. Provision a test Supabase/PostgreSQL database; set `DATABASE_URL`; run full Django test suite including `TestCase`/DB-backed tests.
2. Add DB-backed workflow tests: booking creation, assignment accept/reject, trip start/complete, delivery create/status, permission cross-user/cross-organisation cases.
3. Validate authentication against a configured Supabase project.
4. Remove/replace the remaining placeholder test in `test_api_integration.py`.
