from django.db import models
from django.conf import settings
from .base import BaseModel


class TraccarVehicleGeofence(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='traccar_geofences'
    )

    traccar_vehicle_id = models.CharField(max_length=255, db_index=True)
    traccar_geofence_id = models.CharField(max_length=255, db_index=True)

    def __str__(self):
        return f"Geofence {self.traccar_geofence_id}"
