# Customer Mobile Application — Testing

## Automated coverage

- Serializer validation/read-only tests in tests/test_serializers.py.
- Permission/ownership tests in tests/test_permissions.py.
- Booking creation/audit/notification and cancellation tests in tests/test_database_workflows.py and tests/test_new_workflows.py.
- Notification read/unread and profile update tests in tests/test_new_workflows.py.
- Live Supabase/JWKS/provider tests remain outstanding.

## Test strategy

- Serializer/unit tests, permission tests, authentication parsing, and DB-backed workflow/integration tests (pytest-django).
- `RUN_DB_TESTS=1` against a disposable PostgreSQL database; conftest creates domain tables from unmanaged models for test isolation.
- Manual/security/load/RLS/live-provider tests are not yet executed.

## Limitations

- Live Supabase JWT/JWKS, production schema/RLS/grants, payment callbacks, external channels, uploads, realtime, and load testing remain outstanding.
- Documentation claims do not substitute for execution.
