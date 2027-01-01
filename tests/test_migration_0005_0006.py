import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.mark.django_db(transaction=True)
def test_administration_migrations_0005_and_0006_on_disposable_database():
    executor = MigrationExecutor(connection)
    executor.migrate([("administration", "0004_setupstate")])

    old_apps = executor.loader.project_state(
        [("administration", "0004_setupstate")]
    ).apps
    SetupState = old_apps.get_model("administration", "SetupState")
    SetupState.objects.using("default").update_or_create(
        pk=1,
        defaults={
            "is_setup_required": True,
            "setup_in_progress": False,
            "setup_completed_at": None,
            "setup_completed_by": None,
        },
    )

    executor = MigrationExecutor(connection)
    executor.migrate(
        [
            ("administration", "0005_setupattempt"),
            ("administration", "0006_setupstate_singleton"),
        ]
    )

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'setup_attempt'
            ORDER BY ordinal_position
            """
        )
        columns = cursor.fetchall()
        cursor.execute(
            """
            SELECT constraint_name, constraint_type
            FROM information_schema.table_constraints
            WHERE table_schema = 'public'
              AND table_name = 'setup_attempt'
            """
        )
        constraints = cursor.fetchall()
        cursor.execute(
            """
            SELECT indexname
            FROM pg_indexes
            WHERE schemaname = 'public'
              AND tablename = 'setup_attempt'
            """
        )
        indexes = {row[0] for row in cursor.fetchall()}
        cursor.execute(
            "SELECT count(*) FROM public.setup_state WHERE id = 1"
        )
        singleton_count = cursor.fetchone()[0]

    column_names = {row[0] for row in columns}
    assert {
        "id",
        "idempotency_key",
        "request_hash",
        "status",
        "email",
        "full_name",
        "auth_user_id",
        "profile_id",
        "staff_id",
    }.issubset(column_names)
    assert any(kind == "PRIMARY KEY" for _, kind in constraints)
    assert any(
        name == "setup_attempt_idempotency_key_key"
        for name, _ in constraints
    )
    assert any(
        name == "setup_attempt_request_hash_key"
        for name, _ in constraints
    )
    assert "setup_attempt_status_lease_idx" in indexes
    assert singleton_count == 1

    executor = MigrationExecutor(connection)
    executor.migrate([("administration", "0004_setupstate")])
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT to_regclass('public.setup_attempt') IS NULL
            """
        )
        setup_attempt_removed = cursor.fetchone()[0]
    assert setup_attempt_removed is True

    executor = MigrationExecutor(connection)
    executor.migrate(
        [
            ("administration", "0005_setupattempt"),
            ("administration", "0006_setupstate_singleton"),
        ]
    )
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT count(*) FROM public.setup_state WHERE id = 1"
        )
        assert cursor.fetchone()[0] == 1
