from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("administration", "0004_setupstate"),
    ]

    operations = [
        migrations.CreateModel(
            name="SetupAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("idempotency_key", models.CharField(max_length=160, unique=True)),
                ("scope", models.CharField(default="admin.setup.initial", max_length=100)),
                ("request_hash", models.CharField(max_length=128, unique=True)),
                ("status", models.CharField(choices=[("in_progress", "In progress"), ("completed", "Completed"), ("failed", "Failed")], default="in_progress", max_length=20)),
                ("email", models.EmailField()),
                ("full_name", models.CharField(max_length=160)),
                ("auth_user_id", models.UUIDField(null=True, blank=True, unique=True)),
                ("profile_id", models.BigIntegerField(null=True, blank=True)),
                ("staff_id", models.BigIntegerField(null=True, blank=True)),
                ("supabase_email_confirmed_at", models.DateTimeField(null=True, blank=True)),
                ("failure_code", models.CharField(max_length=100, blank=True, default="")),
                ("failure_reason", models.TextField(blank=True, default="")),
                ("retryable", models.BooleanField(default=False)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("completed_at", models.DateTimeField(null=True, blank=True)),
                ("lease_expires_at", models.DateTimeField(null=True, blank=True)),
                ("locked_by", models.CharField(blank=True, default="", max_length=100)),
                ("recovery_count", models.PositiveIntegerField(default=0)),
            ],
            options={
                "db_table": "setup_attempt",
                "indexes": [
                    models.Index(fields=["status", "lease_expires_at"], name="setup_attempt_status_lease_idx"),
                ],
            },
        ),
    ]