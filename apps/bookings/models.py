from django.db import models


class Booking(models.Model):
    booking_reference = models.UUIDField(unique=True)
    customer = models.ForeignKey("customers.CustomerProfile", on_delete=models.RESTRICT)
    service_type = models.CharField(
        max_length=30,
        choices=[
            ("ride", "ride"),
            ("delivery", "delivery"),
            ("ticketed_journey", "ticketed_journey"),
        ],
    )
    pickup_address = models.TextField()
    pickup_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    pickup_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    destination_address = models.TextField()
    destination_latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    destination_longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=30,
        default="requested",
        choices=[
            ("requested", "requested"),
            ("quoted", "quoted"),
            ("assigned", "assigned"),
            ("accepted", "accepted"),
            ("arriving", "arriving"),
            ("in_progress", "in_progress"),
            ("completed", "completed"),
            ("cancelled", "cancelled"),
            ("failed", "failed"),
        ],
    )
    estimated_fare = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    final_fare = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="SLE")
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = '"public"."bookings"'


class BookingStop(models.Model):
    booking = models.ForeignKey("bookings.Booking", on_delete=models.CASCADE, related_name="stops")
    stop_order = models.IntegerField()
    address_text = models.TextField()
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    instructions = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"public"."booking_stops"'


class BookingAssignment(models.Model):
    booking = models.ForeignKey("bookings.Booking", on_delete=models.CASCADE, related_name="assignments")
    driver = models.ForeignKey("drivers.DriverProfile", on_delete=models.SET_NULL, null=True, blank=True)
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        default="offered",
        choices=[
            ("offered", "offered"),
            ("accepted", "accepted"),
            ("declined", "declined"),
            ("active", "active"),
            ("completed", "completed"),
            ("cancelled", "cancelled"),
        ],
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    assigned_by = models.ForeignKey("accounts.UserProfile", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"public"."booking_assignments"'
