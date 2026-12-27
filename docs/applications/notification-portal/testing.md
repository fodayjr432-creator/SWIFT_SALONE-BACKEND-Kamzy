# Notification Management Portal — Testing

## Automated coverage

- Notification creation/read/unread/mark-read tests in tests/test_new_workflows.py.
- Template catalog/content tests remain to be added.
- Channel delivery/retry/admin tests remain outstanding.

## Test strategy

- Serializer/unit tests, permission tests, authentication parsing, and DB-backed workflow/integration tests (pytest-django).
- `RUN_DB_TESTS=1` against a disposable PostgreSQL database; conftest creates domain tables from unmanaged models for test isolation.
- Manual/security/load/RLS/live-provider tests are not yet executed.

## Limitations

- Live Supabase JWT/JWKS, production schema/RLS/grants, payment callbacks, external channels, uploads, realtime, and load testing remain outstanding.
- Documentation claims do not substitute for execution.
