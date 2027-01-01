from django.db import models


class PaymentMethod(models.Model):
    user = models.ForeignKey("accounts.UserProfile", on_delete=models.CASCADE, related_name="payment_methods")
    method_type = models.CharField(
        max_length=30,
        choices=[
            ("orange_money", "orange_money"),
            ("cash", "cash"),
            ("other", "other"),
        ],
    )
    provider_name = models.CharField(max_length=80, null=True, blank=True)
    provider_reference = models.TextField(null=True, blank=True)
    is_default = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        default="active",
        choices=[
            ("active", "active"),
            ("disabled", "disabled"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."payment_methods"'


class Payment(models.Model):
    payment_reference = models.UUIDField(unique=True)
    booking = models.ForeignKey("bookings.Booking", on_delete=models.RESTRICT)
    user = models.ForeignKey("accounts.UserProfile", on_delete=models.RESTRICT)
    payment_method = models.ForeignKey("payments.PaymentMethod", on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="SLE")
    status = models.CharField(
        max_length=24,
        default="pending",
        choices=[
            ("pending", "pending"),
            ("processing", "processing"),
            ("verified", "verified"),
            ("failed", "failed"),
            ("cancelled", "cancelled"),
            ("refunded", "refunded"),
            ("partially_refunded", "partially_refunded"),
        ],
    )
    idempotency_key = models.CharField(max_length=160, unique=True, null=True, blank=True)
    provider_reference = models.CharField(max_length=180, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."payments"'


class PaymentTransaction(models.Model):
    payment = models.ForeignKey("payments.Payment", on_delete=models.RESTRICT, related_name="transactions")
    transaction_type = models.CharField(
        max_length=30,
        choices=[
            ("charge", "charge"),
            ("refund", "refund"),
            ("reversal", "reversal"),
            ("adjustment", "adjustment"),
        ],
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    provider_transaction_reference = models.CharField(max_length=180, unique=True, null=True, blank=True)
    status = models.CharField(max_length=24)
    details = models.JSONField(default=dict)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."payment_transactions"'


class Refund(models.Model):
    payment = models.ForeignKey("payments.Payment", on_delete=models.RESTRICT, related_name="refunds")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(
        max_length=24,
        default="requested",
        choices=[
            ("requested", "requested"),
            ("approved", "approved"),
            ("processing", "processing"),
            ("completed", "completed"),
            ("rejected", "rejected"),
            ("failed", "failed"),
        ],
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."refunds"'
