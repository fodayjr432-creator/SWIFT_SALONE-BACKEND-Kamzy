from django.db import models


class Notification(models.Model):
    user = models.ForeignKey("accounts.UserProfile", on_delete=models.CASCADE, related_name="notifications")
    type = models.CharField(max_length=80)
    title = models.CharField(max_length=180)
    message = models.TextField()
    status = models.CharField(max_length=20, default="unread")
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."notifications"'
