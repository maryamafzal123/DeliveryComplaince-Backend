from rest_framework import serializers
from app.models import Vehicle


class AdminVehicleListSerializer(serializers.ModelSerializer):
    """Used for listing vehicles — lightweight."""

    class Meta:
        model = Vehicle
        fields = [
            'id',
            'type',
            'traccar_vehicle_id',
            'traccar_vehicle_name',
            'client_vehicle_no',
            'client_vehicle_id',
            'created_at',
        ]
        read_only_fields = fields


class AdminVehicleDetailSerializer(serializers.ModelSerializer):
    """Used for retrieving a single vehicle — full detail."""

    class Meta:
        model = Vehicle
        fields = [
            'id',
            'type',
            'traccar_vehicle_id',
            'traccar_vehicle_name',
            'client_vehicle_no',
            'client_vehicle_id',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class AdminVehicleCreateSerializer(serializers.ModelSerializer):
    """Used when admin creates a new vehicle."""

    class Meta:
        model = Vehicle
        fields = [
            'type',
            'traccar_vehicle_id',
            'traccar_vehicle_name',
            'client_vehicle_no',
            'client_vehicle_id',
        ]

    def validate_client_vehicle_no(self, value):
        if value and Vehicle.objects.filter(client_vehicle_no=value).exists():
            raise serializers.ValidationError("A vehicle with this client vehicle number already exists.")
        return value


class AdminVehicleUpdateSerializer(serializers.ModelSerializer):
    """Used when admin updates an existing vehicle."""

    class Meta:
        model = Vehicle
        fields = [
            'type',
            'traccar_vehicle_id',
            'traccar_vehicle_name',
            'client_vehicle_no',
            'client_vehicle_id',
        ]

    def validate_client_vehicle_no(self, value):
        if value:
            qs = Vehicle.objects.filter(client_vehicle_no=value)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError("A vehicle with this client vehicle number already exists.")
        return value
