from django.db import models
from django.utils import timezone


class PlatformRole(models.TextChoices):
    EXECUTIVE = "executive", "Executive"
    CENTRAL = "central", "Central"
    FINANCE = "finance", "Finance"
    STAFF = "staff", "Staff"


class AccountStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
    DEACTIVATED = "deactivated", "Deactivated"


class PlatformStaff(models.Model):
    auth_user_id = models.UUIDField(unique=True)
    role = models.CharField(max_length=20, choices=PlatformRole.choices, default=PlatformRole.STAFF)
    region = models.CharField(max_length=100, blank=True, default="")
    account_status = models.CharField(max_length=20, choices=AccountStatus.choices, default=AccountStatus.PENDING)
    is_active = models.BooleanField(default=False)
    approved_by = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "platform_staff"


class AdminAuditLog(models.Model):
    actor_id = models.UUIDField(null=True, blank=True)
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100)
    target_id = models.CharField(max_length=100)
    previous_state = models.CharField(max_length=100, blank=True, default="")
    new_state = models.CharField(max_length=100, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "admin_audit_log"


class SetupAttemptStatus(models.TextChoices):
    IN_PROGRESS = "in_progress", "In progress"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class SetupAttempt(models.Model):
    """Durable one-time setup attempt used for idempotent retries and recovery.

    The primary key is the attempt identifier embedded in Supabase user
    metadata. ``idempotency_key`` and ``request_hash`` are unique so a repeated
    credential set cannot create a second administrator. ``auth_user_id`` is
    also unique to prevent two attempts from adopting the same Auth identity.
    """

    idempotency_key = models.CharField(max_length=160, unique=True)
    scope = models.CharField(max_length=100, default="admin.setup.initial")
    request_hash = models.CharField(max_length=128, unique=True)
    status = models.CharField(
        max_length=20,
        choices=SetupAttemptStatus.choices,
        default=SetupAttemptStatus.IN_PROGRESS,
    )
    email = models.EmailField()
    full_name = models.CharField(max_length=160)
    auth_user_id = models.UUIDField(null=True, blank=True, unique=True)
    profile_id = models.BigIntegerField(null=True, blank=True)
    staff_id = models.BigIntegerField(null=True, blank=True)
    supabase_email_confirmed_at = models.DateTimeField(null=True, blank=True)
    failure_code = models.CharField(max_length=100, blank=True, default="")
    failure_reason = models.TextField(blank=True, default="")
    retryable = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    locked_by = models.CharField(max_length=100, blank=True, default="")
    recovery_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "setup_attempt"
        indexes = [
            models.Index(
                fields=["status", "lease_expires_at"],
                name="setup_attempt_status_lease_idx",
            )
        ]


class SetupState(models.Model):
    """Singleton model tracking durable one-time setup state.

    There is exactly one row (pk=1). It is used to serialize concurrent
    initial-registration attempts and to record whether setup has completed.
    """

    is_setup_required = models.BooleanField(default=True)
    setup_in_progress = models.BooleanField(default=False)
    setup_started_at = models.DateTimeField(null=True, blank=True)
    setup_completed_at = models.DateTimeField(null=True, blank=True)
    setup_completed_by = models.UUIDField(null=True, blank=True)
    version = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "setup_state"

    def save(self, *args, **kwargs):
        # Enforce singleton pattern: always use pk=1
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_singleton(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

from django.db import models
from django.db import models


class IdempotencyKey(models.Model):
    key = models.CharField(max_length=160, unique=True)
    scope = models.CharField(max_length=100)
    request_hash = models.CharField(max_length=128)
    response_status = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "idempotency_keys"
        unique_together = ("key", "scope")
