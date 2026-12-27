# C2 Authorization/Mutation Hardening — Verification

**Product:** Swift Salone  
**Component:** Swift Salone Backend  
**Date:** 2026-12-26  
**Stage:** Phase C2 authorization/mutation hardening (approved with proposed scope)  
**Result:** **Implemented and verified. Full suite 88 passed, 0 failed.**

## 1. Scope and changes

C2 addressed audit findings A1-A5 plus the `/fleet/me/` reverse-accessor defect. Domain models, URLs, unmanaged schema mappings, and migrations were unchanged.

| Area | Change | Files |
|---|---|---|
| Active account | Added `IsActiveAccount` to `CustomerProfileViewSet`, `CustomerAddressViewSet`, `DeliveryRequestViewSet`, and the booking cancel action. | `apps/customers/api/views.py`, `apps/deliveries/api/views.py`, `apps/bookings/api/views.py` |
| Booking mutations | Customer `PATCH`/`PUT`/`DELETE` now requires status `requested` or `quoted` and no `offered`/`accepted`/`active` assignment. | `apps/bookings/api/views.py` |
| Profile pk | `CustomerProfileViewSet.get_object` resolves `/profile/<pk>/` by pk and returns 404 on mismatch; `/profile/me/` still resolves the authenticated profile. | `apps/customers/api/views.py` |
| Fleet roles | `IsFleetManager` now allows owner and manager; `IsBusinessUser`/`IsAdmin` remain owner-only. | `apps/common/permissions.py` |
| Fleet PATCH | Removed PATCH from `DriverVehicleAssignmentViewSet`; create/unassign remain POST with write-role checks. | `apps/organizations/api/views.py` |
| Fleet membership fix | Replaced the invalid `profile.company_users` reverse accessor with `profile.company_memberships` in `FleetAccountView` and `FleetCompanyViewSet.list`, fixing a 500 on `/fleet/me/`. | `apps/organizations/api/views.py` |
| Regression tests | Added five C2 workflow tests and updated permission unit tests for owner/manager, dispatcher/staff, and pending/suspended/closed accounts. | `tests/test_new_workflows.py`, `tests/test_permissions.py` |

### Deliberately not changed in C2

- Delivery update/destroy state windows beyond the existing terminal-state guard remain a business-rule gap (A6) and were not part of the approved C2 scope.
- Cash settlement still accepts an explicit positive amount; refund/payment status checks, assignment verification/availability, and other A6 business-rule gaps remain open.
- Platform-admin/dispatch APIs and role model remain out of scope for this milestone.
- No live Supabase/RLS/provider/load/security verification was performed.

## 2. Regression coverage

Added in `tests/test_new_workflows.py::C2AuthorizationHardeningTests`:

1. `test_pending_customer_cannot_use_protected_endpoints` — pending account is rejected on customer profile/address, booking list, delivery list, and booking cancel.
2. `test_customer_can_modify_booking_before_dispatch_and_not_after` — requested and clean quoted bookings are editable; offered/accepted/active assignments and quoted-with-offer block PATCH/DELETE; hard delete is blocked after dispatch.
3. `test_profile_detail_uses_pk_and_me_uses_authenticated_profile` — `/profile/<own pk>/` returns 200, `/profile/<other pk>/` returns 404, and `/profile/me/` returns the authenticated profile.
4. `test_fleet_assignment_patch_is_not_allowed` — PATCH on a driver-vehicle assignment returns 405 after creation.
5. `test_fleet_me_returns_memberships_for_owner_and_manager` — `/fleet/me/` returns memberships for owner and manager, covering the fixed reverse accessor.

Updated in `tests/test_permissions.py`:

- `test_fleet_manager_allows_owner_and_manager`
- `test_fleet_manager_denies_dispatcher_and_staff`
- `test_active_account_requires_active_status` now covers pending, suspended, and closed.

Targeted run: `tests/test_permissions.py` plus `C2AuthorizationHardeningTests` → **16 passed**.

## 3. Verification commands/results

```text
python -m compileall -q apps config api tests
→ COMPILE_OK

python manage.py check
→ System check identified no issues (0 silenced).

python manage.py makemigrations --check --dry-run
→ No changes detected

python -m pytest -q   (with RUN_DB_TESTS=1 and disposable PostgreSQL)
→ 88 passed, 0 failed (exit 0)
```

The full suite includes 88 collected tests: the previous 83 plus the five C2 workflow tests (permission unit tests were updated without changing their count). The pre-C2 archive remains the rollback point for C2; the post-C2 archive is the current recovery point for C3/C4 structural work.

## 4. Recovery point

- Pre-C2 archive: `C:\Users\1\AppData\Local\Temp\kilo\swift-salone-backup-pre-c2-20261226T221701Z.zip`
  - Verified: 227 files, 283,199 bytes, all member hashes/sizes matched.
  - Report: `docs/reports/pre-c2-backup-verification.md`
  - Use this only to roll back C2 itself; it predates the C2 edits.
- Post-C2 archive: `C:\Users\1\AppData\Local\Temp\kilo\swift-salone-backup-post-c2-20261226T225933Z.zip`
  - Verified: 230 files, 293,150 bytes, all member hashes/sizes matched.
  - Report: `docs/reports/post-c2-backup-verification.md`
  - This is the current recovery point for C3/C4 structural work and includes the C2 code/tests/docs and the verification/legal reports.
- Create a new archive before any further structural changes, destructive operation, or C4 façade work.

## 5. Remaining risks / next steps

- A6 business-rule gaps (delivery edit windows, cash amount/fare linkage, refund/payment status, assignment verification/availability, default payment method) remain open and need product/security decisions plus tests.
- The placeholder API-root test and some edge tests (address CRUD, payment-method CRUD, delivery cancel edges, template catalog) remain.
- Live Supabase JWT/JWKS, PostgreSQL/Supabase schema/RLS/grants, provider callbacks, load/performance, and security abuse testing remain unverified.
- No deploy, merge, commit, push, production database change, or security sign-off was performed.

## 6. Next action

Proceed only with the separately approved C3/C4 work: create a fresh backup, then extract services incrementally and add content-aware integration façades with full-suite/route/permission verification after each step.