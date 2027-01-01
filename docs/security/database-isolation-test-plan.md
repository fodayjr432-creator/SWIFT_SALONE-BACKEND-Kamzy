# Database Isolation Test Plan

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Purpose

Define tests that verify cross-tenant data isolation at both the Django application level and (if implemented) the PostgreSQL RLS level. These tests must run against an **isolated test database** — never production.

---

## 2. Test Identity Matrix

| Test Identity | Supabase Auth Role | Swift Salone Role | Company | Use Case |
|---------------|-------------------|-------------------|---------|----------|
| Customer A | authenticated | customer | None | Booking owner |
| Customer B | authenticated | customer | None | Different booking owner |
| Driver A | authenticated | driver | Company 1 | Assigned driver |
| Driver B | authenticated | driver | Company 1 | Different driver |
| Fleet Manager | authenticated | fleet_manager | Company 1 | Company staff |
| Dispatcher | authenticated | dispatcher | Company 1 | Company staff |
| Staff | authenticated | staff | Company 1 | Company staff |
| Platform Executive | authenticated | executive | None | Platform admin |
| Unauthenticated | anon | None | None | No token |

**Constraint:** Supabase JWT roles (`anon`, `authenticated`) are NOT equivalent to Swift Salone business roles. Test identities must have `UserProfile` and `CompanyUser` records that establish business role context.

---

## 3. Test Scenarios

### 3.1 Customer Data Isolation

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-CUST-01 | Customer A GETs Customer B's profile | 404 or 403 (not found/forbidden) |
| ISO-CUST-02 | Customer A GETs Customer B's bookings | Empty list or 403 |
| ISO-CUST-03 | Customer A UPDATEs Customer B's address | 403 or 404 |
| ISO-CUST-04 | Customer A DELETEs Customer B's payment method | 403 or 404 |
| ISO-CUST-05 | Customer A can GET own profile | 200 |
| ISO-CUST-06 | Customer A can GET own bookings | 200 with own data only |

### 3.2 Company-Level Tenant Isolation

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-COMP-01 | Company 1 driver GETs Company 2 vehicles | Empty list or 403 |
| ISO-COMP-02 | Company 1 fleet manager GETs Company 2 bookings | Empty list or 403 |
| ISO-COMP-03 | Company 1 staff GETs Company 2 platform_staff | Empty list or 403 |
| ISO-COMP-04 | Company 1 manager can manage own vehicles | 200 |
| ISO-COMP-05 | Company 1 dispatcher can dispatch own bookings | 200 |

### 3.3 Driver Data Isolation

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-DRV-01 | Driver A GETs Driver B's location updates | Empty list or 403 |
| ISO-DRV-02 | Driver A UPDATEs Driver B's availability | 403 or 404 |
| ISO-DRV-03 | Driver A accepts Driver B's trip offer | 403 or 409 (conflict) |
| ISO-DRV-04 | Driver A can UPDATE own availability | 200 |

### 3.4 Role-Based Authorization

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-AUTH-01 | Customer accesses `/api/v1/admin/` endpoints | 403 |
| ISO-AUTH-02 | Staff accesses finance refund approval | 403 |
| ISO-AUTH-03 | Dispatcher accesses Platform Executive functions | 403 |
| ISO-AUTH-04 | Platform Executive accesses admin dashboard | 200 |
| ISO-AUTH-05 | Finance staff approves refund | 200 |
| ISO-AUTH-06 | Non-finance staff approves refund | 403 |

### 3.5 Protected System Tables

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-SYS-01 | Any user modifies `admin_audit_log` | 403 |
| ISO-SYS-02 | Any user modifies `setup_state` | 403 |
| ISO-SYS-03 | Any user modifies `idempotency_keys` | 403 |
| ISO-SYS-04 | Platform Executive reads `admin_audit_log` | 200 |

### 3.6 Positive Control Tests

| Test ID | Scenario | Expected Result |
|---------|----------|-----------------|
| ISO-POS-01 | Customer creates own booking | 201 |
| ISO-POS-02 | Customer cancels own booking before dispatch | 200 |
| ISO-POS-03 | Fleet manager assigns driver to booking | 200 |
| ISO-POS-04 | Driver accepts offered assignment | 200 |
| ISO-POS-05 | Finance staff creates refund | 201 |

---

## 4. Test Environment Requirements

| Requirement | Specification |
|-------------|---------------|
| Database | Isolated PostgreSQL instance (not production Supabase) |
| Schema | Mirror of `public.*` application tables via `managed=False` models |
| Auth | Mock Supabase JWT or isolated Supabase test project |
| Test users | Pre-seeded `UserProfile`, `CustomerProfile`, `DriverProfile`, `CompanyUser`, `TransportCompany` records |
| Concurrency | Tests must not share state between runs |
| Cleanup | Database reset between test runs |

---

## 5. Why the 41 DB-Backed Tests Cannot Currently Run

1. **No `TEST` key in DATABASES** — Django test framework requires a `TEST` override to create an isolated test database. Current `DATABASES` only has `default` with no `TEST` configuration.
2. **No disposable test database** — The `conftest.py` `_create_test_schema()` function creates tables in the **same database** Django connects to (production Supabase). Running `RUN_DB_TESTS=1` attempts to create tables in production.
3. **pytest-django setup failure** — When `RUN_DB_TESTS=1`, the `django_db_setup` fixture calls `_create_test_schema()`, but pytest-django's test database creation fails because no test database is configured.
4. **Production protection** — Tests must never run against production Supabase to avoid data corruption.

### Recommended Test Database Setup

```python
# config/settings/test.py (new file)
from .base import *

DATABASES["default"]["TEST"] = {
    "NAME": "test_swift_salone",
}
```

Or use a separate disposable PostgreSQL instance:

```python
DATABASES["default"] = _database_config_from_url(os.getenv("TEST_DATABASE_URL", ""))
```

---

## 6. RLS-Level Tests (If Policies Are Implemented)

If RLS policies are added in the future, add tests that connect directly as `anon` and `authenticated` roles:

```sql
-- Test as Customer A role
SET ROLE authenticated;
SELECT * FROM public.users WHERE auth_user_id = 'customer-b-uuid'; -- Should return 0 rows
RESET ROLE;
```

---

## 7. Files Inspected

- `tests/conftest.py` — test database setup logic
- `config/settings/base.py` — DATABASES configuration
- All 15 app `models.py` files — table relationships for test fixtures
- `tests/test_*.py` — existing test patterns

---

## 8. Recommendation

1. Create `config/settings/test.py` with a disposable test database
2. Configure `TEST_DATABASE_URL` environment variable
3. Run DB-backed tests against the isolated test database
4. Never run tests against production Supabase
