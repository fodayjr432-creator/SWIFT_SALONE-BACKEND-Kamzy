from django.db import models


class CustomerProfile(models.Model):
    user = models.OneToOneField("accounts.UserProfile", on_delete=models.CASCADE, related_name="customer_profile")
    date_of_birth = models.DateField(null=True, blank=True)
    profile_photo_path = models.TextField(null=True, blank=True)
    preferred_language = models.CharField(max_length=40, default="English")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"public"."customer_profiles"'


class CustomerAddress(models.Model):
    customer = models.ForeignKey("customers.CustomerProfile", on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=80, null=True, blank=True)
    address_text = models.TextField()
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."customer_addresses"'
