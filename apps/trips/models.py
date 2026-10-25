from django.db import models


class Trip(models.Model):
    booking = models.OneToOneField("bookings.Booking", on_delete=models.RESTRICT)
    driver = models.ForeignKey("drivers.DriverProfile", on_delete=models.SET_NULL, null=True, blank=True)
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(
        max_length=24,
        default="not_started",
        choices=[
            ("not_started", "not_started"),
            ("in_progress", "in_progress"),
            ("completed", "completed"),
            ("cancelled", "cancelled"),
            ("incident", "incident"),
        ],
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    start_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    end_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."trips"'


class TripStatusHistory(models.Model):
    trip = models.ForeignKey("trips.Trip", on_delete=models.CASCADE, related_name="status_history")
    old_status = models.CharField(max_length=24, null=True, blank=True)
    new_status = models.CharField(max_length=24)
    changed_by = models.ForeignKey("accounts.UserProfile", on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."trip_status_history"'
