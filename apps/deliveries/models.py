from django.db import models


class DeliveryRequest(models.Model):
    booking = models.OneToOneField("bookings.Booking", on_delete=models.CASCADE)
    sender_name = models.CharField(max_length=160, null=True, blank=True)
    sender_phone = models.CharField(max_length=30, null=True, blank=True)
    recipient_name = models.CharField(max_length=160, null=True, blank=True)
    recipient_phone = models.CharField(max_length=30, null=True, blank=True)
    parcel_description = models.TextField(null=True, blank=True)
    parcel_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    delivery_fee = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(
        max_length=24,
        default="requested",
        choices=[
            ("requested", "requested"),
            ("assigned", "assigned"),
            ("picked_up", "picked_up"),
            ("in_transit", "in_transit"),
            ("delivered", "delivered"),
            ("failed", "failed"),
            ("cancelled", "cancelled"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."delivery_requests"'


class DeliveryItem(models.Model):
    delivery_request = models.ForeignKey("deliveries.DeliveryRequest", on_delete=models.CASCADE, related_name="items")
    item_name = models.CharField(max_length=160)
    quantity = models.IntegerField(default=1)
    weight_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"public"."delivery_items"'


class DeliveryProof(models.Model):
    delivery_request = models.ForeignKey("deliveries.DeliveryRequest", on_delete=models.CASCADE, related_name="proof")
    proof_type = models.CharField(
        max_length=40,
        choices=[
            ("photo", "photo"),
            ("signature", "signature"),
            ("recipient_code", "recipient_code"),
            ("other", "other"),
        ],
    )
    storage_path = models.TextField(null=True, blank=True)
    recipient_name = models.CharField(max_length=160, null=True, blank=True)
    captured_by = models.ForeignKey("accounts.UserProfile", on_delete=models.SET_NULL, null=True, blank=True)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."delivery_proof"'
