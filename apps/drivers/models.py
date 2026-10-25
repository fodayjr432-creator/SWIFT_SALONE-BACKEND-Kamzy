from django.db import models


class DriverProfile(models.Model):
    user = models.OneToOneField(
        "accounts.UserProfile",
        on_delete=models.RESTRICT,
        related_name="driver_profile",
    )
    driver_code = models.CharField(max_length=40, unique=True)
    verification_status = models.CharField(
        max_length=20,
        default="pending",
        choices=[
            ("pending", "pending"),
            ("under_review", "under_review"),
            ("verified", "verified"),
            ("rejected", "rejected"),
            ("suspended", "suspended"),
        ],
    )
    availability_status = models.CharField(
        max_length=20,
        default="offline",
        choices=[
            ("offline", "offline"),
            ("available", "available"),
            ("busy", "busy"),
            ("on_break", "on_break"),
        ],
    )
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    joined_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"public"."driver_profiles"'
