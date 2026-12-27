# C4 Integration Façade — Verification

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Date:** 2026-12-27  
**Stage:** Phase C4 integration façades (customer_mobile façade implemented)  
**Result:** **Implemented and verified. Full suite 96 passed, 0 failed.**

## 1. Scope and changes

C4 added integration façade packages under `apps/integrations/<app>` that shape app-specific URL contracts but delegate all business logic to domain services/viewsets. No state machine, validation rule, or side effect is reimplemented.

| Area | Change | Files |
|---|---|---|
| Integration package | New `apps/integrations/` package | `apps/integrations/__init__.py` |
| Customer mobile façade | `customer_profile_me` (GET/PUT/PATCH) and `customer_addresses` (GET/POST) delegate to `apps.customers.api.views` viewsets via `as_view()` | `apps/integrations/customer_mobile/views.py`, `apps/integrations/customer_mobile/urls.py`, `apps/integrations/customer_mobile/__init__.py` |
| URL composition | `/api/v1/integrations/customer/` mounted in `api/v1/urls.py`, alongside (not replacing) existing `/api/v1/customers/` | `api/v1/urls.py` |
| Regression tests | 3 integration façade tests: profile-me returns authenticated profile + patch persists; addresses create/list scoped to customer; booking assign/cancel delegate to domain services (audit/notification/scoping) | `tests/test_integration_customer_mobile.py` |

### Design principles honored
- **Delegate, don't duplicate:** façade views reuse domain viewsets/services; no business logic reimplemented.
- **Preserve existing APIs:** domain `/api/v1/customers/...` routes remain active; integration routes are additive under `/api/v1/integrations/customer/...`.
- **Permissions inherited:** façade views inherit domain viewset permission classes (`IsSupabaseAuthenticated`, `IsCustomer`, `IsActiveAccount`), so active-account and customer scoping are enforced.
- **One writer per aggregate:** domain apps own transactions/side effects; façades own app-facing URL contracts only.

### Deliberately not built in C4
- `integrations/driver_mobile`, `integrations/fleet_management`, `integrations/delivery_management`, payment/notifications façades — follow the same pattern when prioritized; documented as future work in `architecture-migration-map.md` and `target-architecture.md`.
- No OpenAPI/contract artifacts committed yet (deferred per migration map D4/D5).
- No structural moves of domain apps; `apps/customers` etc. remain in place with compatibility.

## 2. Regression coverage

`tests/test_integration_customer_mobile.py` (3 tests):

1. `test_profile_me_facade_returns_authenticated_profile` — GET/PATCH `/api/v1/integrations/customer/profile/me/` returns the authenticated customer's profile and persists updates.
2. `test_addresses_facade_scoped_to_customer` — POST creates an address; GET lists only the caller's addresses; another customer's listing excludes them.
3. `test_assign_and_cancel_facade_delegate_to_domain_services` — booking assign (201) and cancel (200) via domain endpoints still create audit logs, notifications, cancel offered/accepted assignments, and scope bookings to the customer.

Targeted run: `tests/test_integration_customer_mobile.py` → **3 passed**.

## 3. Verification results

```text
python -m compileall -q apps config api tests
→ COMPILE_OK

python manage.py check
→ System check identified no issues (0 silenced).

python manage.py makemigrations --check --dry-run
→ No changes detected

python -m pytest -q   (with RUN_DB_TESTS=1 and disposable PostgreSQL)
→ 96 passed, 0 failed (exit 0)
```

Collected: 96 tests across 13 files (added `test_integration_customer_mobile.py` with 3). No deploy/merge/commit/push/database implementation/security sign-off performed.

## 4. Recovery point

- Post-C3 archive: `C:\Users\1\AppData\Local\Temp\kilo\swift-salone-backup-post-c3-20261227T102428Z.zip` (233 files, verified) — recovery point for C4.
- A fresh post-C4 archive should be created before C5/C6 or any destructive operation. Git CLI remains unavailable.

## 5. Next action

Proceed to C5 documentation/decision registers and C6 final verification only after approval and a fresh backup. Additional integration façades (driver_mobile, fleet_management, etc.) follow the customer_mobile pattern when prioritized.