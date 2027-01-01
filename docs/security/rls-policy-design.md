# RLS Policy Design

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Current RLS State

| Property | Value |
|----------|-------|
| RLS enabled on | All 22 `public.*` application tables |
| RLS policies | **Zero** on all tables |
| FORCED | False on all tables |
| Table owner | `postgres` (all tables) |
| `postgres` BYPASSRLS | True |

With RLS enabled but zero policies, **all row-level access is denied** for non-table-owner roles (`anon`, `authenticated`, any future app role). Since `postgres` bypasses RLS, Django is unaffected. For any client-side or dedicated-app-role access, policies must be created.

---

## 2. Access Architecture Decision

**No direct client-side database access is required.** The frontend communicates exclusively through Django REST Framework APIs. RLS policies are therefore **not required for current operation**.

However, RLS policies should be designed as **defense-in-depth** in case:
1. Direct Supabase client access is added in the future
2. A dedicated application role without BYPASSRLS is adopted
3. Database-level isolation is needed as an additional control

---

## 3. Policy Matrix by Table

### Core application tables

| Table | RLS | Policies Needed | Access Path | Client Access Required? |
|-------|-----|-----------------|-------------|------------------------|
| `public.users` | ENABLED | Customer/Staff self + staff read | Django ORM | No |
| `public.bookings` | ENABLED | Customer own + company staff scoped | Django ORM | No |
| `public.trips` | ENABLED | Driver own + company staff scoped | Django ORM | No |
| `public.delivery_requests` | ENABLED | Customer own + driver assigned + staff | Django ORM | No |
| `public.payments` | ENABLED | Customer own + finance staff | Django ORM | No |
| `public.refunds` | ENABLED | Finance staff only | Django ORM | No |
| `public.platform_staff` | ENABLED | Platform staff self + executive | Django ORM | No |
| `public.setup_state` | ENABLED | None (setup only) | Django ORM | No |
| `public.admin_audit_log` | ENABLED | Executive read only | Django ORM | No |
| `public.idempotency_keys` | ENABLED | None (internal) | Django ORM | No |
| `public.transport_companies` | ENABLED | Company members read | Django ORM | No |
| `public.company_users` | ENABLED | Company members own membership | Django ORM | No |
| `public.customer_profiles` | ENABLED | Customer own profile | Django ORM | No |
| `public.customer_addresses` | ENABLED | Customer own addresses | Django ORM | No |
| `public.driver_profiles` | ENABLED | Driver own profile + company staff | Django ORM | No |
| `public.driver_vehicle_assignments` | ENABLED | Driver own + company staff | Django ORM | No |
| `public.vehicles` | ENABLED | Company staff scoped | Django ORM | No |
| `public.booking_assignments` | ENABLED | Driver own + company staff | Django ORM | No |
| `public.notifications` | ENABLED | User own notifications | Django ORM | No |
| `public.delivery_items` | ENABLED | Via delivery_request | Django ORM | No |
| `public.delivery_proof` | ENABLED | Via delivery_request | Django ORM | No |
| `public.payment_methods` | ENABLED | Customer own payment methods | Django ORM | No |
| `public.payment_transactions` | ENABLED | Via payment | Django ORM | No |

---

## 4. Role Definitions for RLS

RLS policies must map Supabase auth roles to Swift Salone business concepts:

| PostgreSQL Role | Maps To | Source |
|-----------------|---------|--------|
| `anon` | Unauthenticated user | Supabase anon key |
| `authenticated` | Any authenticated Supabase user | Supabase authenticated key |
| `service_role` | Backend server-side only | Supabase service role key |

**Important:** A Supabase JWT role (`authenticated`) is **not** equivalent to a Swift Salone business role (customer, driver, fleet manager, etc.). RLS policies using `auth.role = 'authenticated'` grant access to **any** authenticated user, which is too broad for multi-tenant isolation.

---

## 5. Recommended Policy Design (If Client Access Is Added)

### Policy approach: `auth.uid()` mapping

Swift Salone stores `auth_user_id` (UUID) in `public.users.auth_user_id`. Supabase JWT `sub` claim contains the same UUID. RLS policies can join on this:

```sql
-- Example: users table - user can read own profile
CREATE POLICY users_select_own ON public.users
  FOR SELECT TO authenticated
  USING (auth_user_id = auth.uid()::uuid);
```

### Role-to-table policy matrix

| Table | Role | Policy | Condition |
|-------|------|--------|-----------|
| users | authenticated | SELECT own | `auth_user_id = auth.uid()::uuid` |
| users | authenticated | UPDATE own | `auth_user_id = auth.uid()::uuid` |
| bookings | authenticated | SELECT own | `customer_id IN (SELECT id FROM customer_profiles WHERE user_id = auth.uid()::uuid)` |
| bookings | authenticated | INSERT | `customer_id IN (SELECT id FROM customer_profiles WHERE user_id = auth.uid()::uuid)` |
| trips | authenticated | SELECT own | Via booking->customer->user |
| trips | authenticated | UPDATE status | Driver owns the trip via assignment |
| payments | authenticated | SELECT own | `user_id = auth.uid()::uuid` |
| refunds | service_role only | — | No client access |
| platform_staff | service_role only | — | No client access |
| setup_state | service_role only | — | No client access |
| admin_audit_log | service_role only | — | No client access |

**Note:** These policies are **proposed only**. They require:
1. Verification that `auth.uid()` is reliably populated in the Supabase JWT
2. Verification that `auth_user_id` values match `sub` claim values
3. Testing in an isolated environment
4. Explicit approval before implementation

---

## 6. FORCED RLS Consideration

Currently `FORCED=False` on all tables. This means table owners (`postgres`) bypass RLS even when policies exist.

- **If Django continues as `postgres`**: FORCED has no effect (BYPASSRLS already bypasses RLS)
- **If a dedicated app role is adopted**: Consider `FORCED=True` on sensitive tables to prevent accidental bypass

**Recommendation:** Keep `FORCED=False` unless a dedicated non-owner application role is implemented.

---

## 7. Tables That Genuinely Need RLS Policies

If and only if direct client-side Supabase database access is introduced:

| Table | Priority | Reason |
|-------|----------|--------|
| `public.users` | High | Contains PII (email, phone, full_name) |
| `public.customer_profiles` | High | Customer PII |
| `public.customer_addresses` | High | Location data |
| `public.bookings` | High | Customer financial and location data |
| `public.trips` | High | Driver and customer movement data |
| `public.payments` | High | Financial data |
| `public.refunds` | High | Financial data |
| `public.driver_profiles` | Medium | Driver PII |
| `public.vehicles` | Medium | Company asset data |
| `public.company_users` | Medium | Company membership |
| `public.notifications` | Medium | User notifications |
| `public.platform_staff` | Low | Internal staff data |
| `public.setup_state` | Low | Setup state (singleton) |
| `public.admin_audit_log` | Low | Audit records |
| `public.idempotency_keys` | Low | Internal idempotency |

Tables NOT needing client RLS policies (Django-only access): all tables, since no client access is required.

---

## 8. Files Inspected

- All 15 app `models.py` files — table names, relationships
- `config/settings/base.py` — database configuration
- Live Supabase PostgreSQL — RLS status, policy count, grants
- `apps/common/permissions.py` — Django permission classes (defines current authorization boundaries)

---

## 9. Recommendation

**Do not create RLS policies at this time.** No direct client-side database access is required. All authorization is enforced in Django application code.

If direct client access is added in the future:
1. Create RLS policies following the matrix above
2. Map policies to `auth.uid()` via `auth_user_id`
3. Test in an isolated environment
4. Consider `FORCED=True` on sensitive tables if using a non-owner app role
5. Obtain explicit approval before implementation
