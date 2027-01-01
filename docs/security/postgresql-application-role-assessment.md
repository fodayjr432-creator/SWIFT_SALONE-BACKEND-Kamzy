# Dedicated PostgreSQL Application Role Assessment

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Current Database Role

Django connects to the Supabase PostgreSQL pooler as the **`postgres`** role.

### Role Attributes (read-only inspection)

| Attribute | Value |
|-----------|-------|
| `rolname` | `postgres` |
| `rolsuper` | False |
| `rolbypassrls` | **True** |
| `rolcanlogin` | True |
| `rolcreaterole` | True |
| `rolcreatedb` | True |
| `rolreplication` | True |

### Assessment

The `postgres` role is **not a least-privilege application role**. It:
- Owns all application tables (bypasses ownership checks)
- Has `BYPASSRLS: True` (RLS policies do not apply)
- Has `rolcreaterole`, `rolcreatedb`, `rolreplication` (unnecessary for runtime)
- Holds full CRUD on all tables including Supabase internal schemas (`auth.*`, `vault.*`, `storage.*`, etc.)

This works for the current Django-mediated architecture but provides no defense-in-depth if the application code has a SQL injection vulnerability or if direct client-side database access is ever added.

---

## 2. Database Operations Required by Django Runtime

Based on inspection of all views, services, and models across all 15 apps:

### Tables Accessed

| Table | SELECT | INSERT | UPDATE | DELETE |
|-------|--------|--------|--------|--------|
| `public.users` | Yes | Yes | Yes | No |
| `public.customer_profiles` | Yes | Yes | Yes | No |
| `public.customer_addresses` | Yes | Yes | Yes | No |
| `public.driver_profiles` | Yes | Yes | Yes | No |
| `public.driver_vehicle_assignments` | Yes | Yes | Yes | Yes (unassign) |
| `public.vehicles` | Yes | Yes | Yes | No |
| `public.bookings` | Yes | Yes | Yes | Yes (destroy) |
| `public.booking_stops` | Yes | Yes | No | No |
| `public.booking_assignments` | Yes | Yes | Yes | No |
| `public.trips` | Yes | Yes | Yes | No |
| `public.trip_status_history` | Yes | Yes | No | No |
| `public.delivery_requests` | Yes | Yes | Yes | Yes (destroy) |
| `public.delivery_items` | Yes | Yes | No | No |
| `public.delivery_proof` | Yes | Yes | No | No |
| `public.payment_methods` | Yes | Yes | Yes | No |
| `public.payments` | Yes | Yes | No | No |
| `public.payment_transactions` | Yes | Yes | No | No |
| `public.refunds` | Yes | Yes | No | No |
| `public.platform_staff` | Yes | Yes | Yes | Yes (destroy) |
| `public.setup_state` | Yes | Yes | Yes | No |
| `public.admin_audit_log` | Yes | Yes | No | No |
| `public.idempotency_keys` | Yes | Yes | No | No |
| `public.notifications` | Yes | Yes | Yes | No |
| `public.driver_location_updates` | Yes | Yes | No | No |

### Sequences

Django uses `BigAutoField` for primary keys. Sequence access is needed for INSERT on all tables with auto-increment primary keys.

### Schemas

- `public` — application tables only
- No access needed to `auth.*`, `vault.*`, `storage.*`, `realtime.*`, `extensions.*`, `comms.*`, `compliance.*`, `crm.*`, `delivery.*`, `fleet.*`, `geo.*`, `iam.*`, `ops.*`, `org.*`, `reporting.*`

### Functions

None directly called — Django ORM handles all database operations.

### Migration Requirements

Only the `administration` app has Django migrations (0001-0004). Domain models are `managed = False`. A dedicated runtime role does NOT need CREATE/ALTER/DROP table privileges for domain tables. Migration/deployment would use a separate identity.

---

## 3. Proposed Role Architecture

Three separated identities are recommended:

### 3.1 Runtime Application Role: `swift_salone_app`

Used by Django for normal request/response operations.

| Privilege | Scope | Rationale |
|-----------|-------|-----------|
| USAGE | `public` schema | Required to access tables |
| SELECT | All `public.*` application tables | Read operations |
| INSERT | All `public.*` application tables | Write operations |
| UPDATE | All `public.*` application tables | Write operations |
| DELETE | `bookings`, `delivery_requests`, `driver_vehicle_assignments`, `platform_staff` | Delete operations |
| USAGE | All sequences used by BigAutoField PKs | INSERT on auto-increment tables |
| NO BYPASSRLS | — | RLS should apply if policies are added |
| NO access to `auth.*`, `vault.*`, `storage.*`, etc. | — | Supabase-internal schemas |
| NO `rolcreaterole`, `rolcreatedb`, `rolreplication` | — | Not needed for runtime |

### 3.2 Migration/Deployment Role: `swift_salone_migrator`

Used only during deployment for `migrate` and `makemigrations`.

| Privilege | Scope | Rationale |
|-----------|-------|-----------|
| All table privileges | `public.*` application tables | Migration operations |
| CREATE/ALTER/DROP | `public` schema | Create/drop tables |
| CREATE/ALTER/DROP | `django_migrations`, `django_content_type` | Django migration tables |
| USAGE | All sequences | Sequence management |

### 3.3 Restricted Administrative Role: `swift_salone_admin`

Used only for administrative operations (setup, staff management).

| Privilege | Scope | Rationale |
|-----------|-------|-----------|
| SELECT, INSERT, UPDATE | `platform_staff`, `setup_state`, `admin_audit_log`, `idempotency_keys` | Admin operations |
| NO DELETE | — | Prevent accidental data loss |

---

## 4. Can the Runtime Role Operate with RLS Enabled Without BYPASSRLS?

**Yes, but only if RLS policies are created first.** Without RLS policies:
- RLS is ENABLED on all tables but has ZERO policies
- With `BYPASSRLS=False`, all row-level access would be denied
- Django would lose access to all data

**Sequence for safe role switch:**
1. Create RLS policies on all tables (with `FORCED=True` if desired)
2. Test RLS policies in an isolated environment
3. Create `swift_salone_app` role without BYPASSRLS
4. Grant least-privilege CRUD to `swift_salone_app`
5. Update `DATABASE_URL` to use `swift_salone_app`
6. Verify Django ORM works without BYPASSRLS
7. Monitor for access errors

**Do not implement an unsafe role switch.** The current `postgres` role with BYPASSRLS works correctly. A role switch requires RLS policies to be in place first.

---

## 5. Files Inspected

All view files across 15 apps:
- `apps/bookings/api/views.py`, `apps/bookings/services.py`
- `apps/trips/api/views.py`
- `apps/deliveries/api/views.py`
- `apps/payments/api/views.py`
- `apps/drivers/api/views.py`
- `apps/organizations/api/views.py`, `apps/organizations/services.py`
- `apps/customers/api/views.py`
- `apps/notifications/api/views.py`
- `apps/administration/api/setup.py`, `apps/administration/api/views.py`
- `apps/audit/services.py`
- `apps/common/views.py`
- `apps/integrations/customer_mobile/views.py`

---

## 6. Recommendation

**Do not create or alter production database roles yet.** The `postgres` role works for the current architecture. A dedicated `swift_salone_app` role is a recommended future enhancement contingent on RLS policy implementation.

**Safe sequence:**
1. Implement RLS policies (requires production approval)
2. Test RLS policies in isolated environment
3. Create `swift_salone_app` role
4. Update `DATABASE_URL` in production
5. Verify all operations work
