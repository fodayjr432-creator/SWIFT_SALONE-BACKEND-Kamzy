# Test Database Setup

**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Date:** 2026-12-31  
**Classification:** Investigation and design document (no production changes)

---

## 1. Overview

Database-backed tests require an **isolated, non-production PostgreSQL database**. The backend must never run tests against the production Supabase database.

## 2. Configuration

### New File: `config/settings/test.py`

Created at `C:\Users\1\Desktop\SWIFT_SALONE-BACKEND-Kamzy\config\settings\test.py`.

This settings module:
- Imports from `config.settings.base`
- Requires `TEST_DATABASE_URL` environment variable
- **Fails closed** if `TEST_DATABASE_URL` is not set (`ImproperlyConfigured`)
- **Fails closed** if `TEST_DATABASE_URL` equals `DATABASE_URL` (points to production)
- **Fails closed** if `TEST_DATABASE_URL` uses the same host as `DATABASE_URL` (same Supabase project)
- Sets `DATABASES["default"]["TEST"]["NAME"] = None` (no test database cloning)

### Environment Variable

| Variable | Required | Description |
|----------|----------|-------------|
| `TEST_DATABASE_URL` | Yes | PostgreSQL connection URL for isolated test database |
| `DATABASE_URL` | Yes | Production database URL (for comparison, fail-closed) |
| `RUN_DB_TESTS` | Yes (=`1`) | Gate for database-backed tests |
| `DJANGO_SETTINGS_MODULE` | `config.settings.test` | Must use test settings for DB tests |

## 3. Safety Guarantees

### Fail-Closed Design

| Check | Behavior |
|-------|----------|
| `TEST_DATABASE_URL` not set | `ImproperlyConfigured` — tests cannot run |
| `TEST_DATABASE_URL` == `DATABASE_URL` | `ImproperlyConfigured` — prevents production targeting |
| Same host as production | `ImproperlyConfigured` — prevents same Supabase project |
| conftest.py detects production DB | `RuntimeError` — refuses to create schema |

### conftest.py Fix

Modified `tests/conftest.py` to:
- `_is_production_database()` — compares current DB connection (name, user, host) against `DATABASE_URL`
- `_create_test_schema()` — raises `RuntimeError` if production database detected
- Schema creation only proceeds if database identity differs from production

## 4. Running Database-Backed Tests

### Prerequisites

1. Provision an isolated PostgreSQL database (not production Supabase)
2. Set `TEST_DATABASE_URL` to the test database connection URL
3. Set `RUN_DB_TESTS=1`
4. Set `DJANGO_SETTINGS_MODULE=config.settings.test`

### Command

```bash
set TEST_DATABASE_URL=postgresql://user:pass@host:5432/test_db
set DATABASE_URL=<production-url>
set RUN_DB_TESTS=1
set DJANGO_SETTINGS_MODULE=config.settings.test
py -3 -m pytest tests/ -m django_db
```

## 5. Why 41 Tests Were Previously Skipped

| Reason | Explanation |
|--------|-------------|
| No `TEST_DATABASE_URL` | No isolated test database configured |
| `RUN_DB_TESTS != "1"` | Test gate not enabled |
| `conftest.py` `_create_test_schema()` | Would write to production database (unsafe) |
| No `TEST` key in DATABASES | Django test framework cannot create test DB |

## 6. What Is Needed to Run the Tests

1. An isolated PostgreSQL database (can be local or cloud, but NOT production Supabase)
2. The `TEST_DATABASE_URL` environment variable set to that database
3. `DJANGO_SETTINGS_MODULE=config.settings.test`
4. `RUN_DB_TESTS=1`

Without these, the 41 database-backed tests **cannot and should not** be executed.

## 7. Files Changed

| File | Change |
|------|--------|
| `config/settings/test.py` | Created — isolated test settings with fail-closed guards |
| `tests/conftest.py` | Modified — production database detection and refusal |
