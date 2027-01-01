from django.db import models


class Vehicle(models.Model):
    company = models.ForeignKey("organizations.TransportCompany", on_delete=models.SET_NULL, null=True, blank=True)
    registration_number = models.CharField(max_length=80, unique=True)
    vehicle_type = models.CharField(max_length=40)
    make = models.CharField(max_length=80, null=True, blank=True)
    model = models.CharField(max_length=80, null=True, blank=True)
    manufacture_year = models.SmallIntegerField(null=True, blank=True)
    passenger_capacity = models.SmallIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        default="pending",
        choices=[
            ("pending", "pending"),
            ("approved", "approved"),
            ("active", "active"),
            ("maintenance", "maintenance"),
            ("suspended", "suspended"),
            ("retired", "retired"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"public"."vehicles"'


class DriverVehicleAssignment(models.Model):
    driver = models.ForeignKey("drivers.DriverProfile", on_delete=models.RESTRICT, related_name="vehicle_assignments")
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.RESTRICT, related_name="driver_assignments")
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    assigned_by = models.ForeignKey("accounts.UserProfile", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"public"."driver_vehicle_assignments"'
