from rest_framework import serializers

from apps.drivers.models import DriverProfile
from apps.organizations.models import CompanyUser, TransportCompany
from apps.vehicles.models import DriverVehicleAssignment, Vehicle


class TransportCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = TransportCompany
        fields = [
            "id",
            "company_name",
            "registration_number",
            "phone",
            "email",
            "address",
            "verification_status",
            "created_at",
        ]
        read_only_fields = fields


class CompanyMembershipSerializer(serializers.ModelSerializer):
    company = TransportCompanySerializer(read_only=True)

    class Meta:
        model = CompanyUser
        fields = ["id", "company", "company_role", "created_at"]
        read_only_fields = fields


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "id",
            "company",
            "registration_number",
            "vehicle_type",
            "make",
            "model",
            "manufacture_year",
            "passenger_capacity",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "company", "created_at"]


class VehicleCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "registration_number",
            "vehicle_type",
            "make",
            "model",
            "manufacture_year",
            "passenger_capacity",
            "status",
        ]

    def validate(self, attrs):
        company = self.context.get("company")
        if company is None:
            raise serializers.ValidationError("Company is required")
        attrs["company"] = company
        return attrs


class DriverVehicleAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DriverVehicleAssignment
        fields = ["id", "driver", "vehicle", "assigned_at", "unassigned_at", "assigned_by"]
        read_only_fields = fields


class DriverVehicleAssignmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DriverVehicleAssignment
        fields = ["driver", "vehicle"]

    def validate(self, attrs):
        company = self.context.get("company")
        vehicle = attrs.get("vehicle")
        driver = attrs.get("driver")
        if company is None or vehicle is None or driver is None:
            raise serializers.ValidationError("driver and vehicle are required")
        if vehicle.company_id != company.id:
            raise serializers.ValidationError("Vehicle is not in your organization")
        active = DriverVehicleAssignment.objects.filter(unassigned_at__isnull=True)
        if active.filter(driver=driver).exclude(vehicle=vehicle).exists():
            raise serializers.ValidationError("Driver is already assigned to another vehicle")
        if active.filter(vehicle=vehicle).exclude(driver=driver).exists():
            raise serializers.ValidationError("Vehicle is already assigned to another driver")
        return attrs


class DriverSummarySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    user_phone = serializers.CharField(source="user.phone", read_only=True, allow_null=True)
    user_email = serializers.CharField(source="user.email", read_only=True, allow_null=True)
    vehicle_registration = serializers.CharField(
        source="vehicle.registration_number", read_only=True, allow_null=True
    )

    class Meta:
        model = DriverProfile
        fields = [
            "id",
            "driver_code",
            "verification_status",
            "availability_status",
            "rating",
            "user_name",
            "user_phone",
            "user_email",
            "vehicle_registration",
        ]