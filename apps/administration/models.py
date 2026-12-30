from django.db import models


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
