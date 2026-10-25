from django.db import models


class DriverLocationUpdate(models.Model):
    driver = models.ForeignKey("drivers.DriverProfile", on_delete=models.CASCADE, related_name="location_updates")
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    accuracy_meters = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    speed_kmh = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    heading_degrees = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."driver_location_updates"'
