from django.db import models


class UserProfile(models.Model):
    auth_user_id = models.UUIDField(unique=True)
    public_id = models.UUIDField(unique=True)
    email = models.EmailField(max_length=254, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    full_name = models.CharField(max_length=160)
    account_status = models.CharField(
        max_length=20,
        default="pending",
        choices=[
            ("pending", "pending"),
            ("active", "active"),
            ("suspended", "suspended"),
            ("closed", "closed"),
        ],
    )
    email_verified_at = models.DateTimeField(null=True, blank=True)
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"public"."users"'


class UserProfileProxy(models.Model):
    class Meta:
        managed = False
        abstract = True
