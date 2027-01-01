from django.db import models


class TransportCompany(models.Model):
    company_name = models.CharField(max_length=180)
    registration_number = models.CharField(max_length=100, unique=True, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    email = models.EmailField(max_length=254, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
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
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."transport_companies"'


class CompanyUser(models.Model):
    company = models.ForeignKey("organizations.TransportCompany", on_delete=models.CASCADE, related_name="company_users")
    user = models.ForeignKey("accounts.UserProfile", on_delete=models.CASCADE, related_name="company_memberships")
    company_role = models.CharField(
        max_length=40,
        default="staff",
        choices=[
            ("owner", "owner"),
            ("manager", "manager"),
            ("dispatcher", "dispatcher"),
            ("staff", "staff"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."company_users"'
