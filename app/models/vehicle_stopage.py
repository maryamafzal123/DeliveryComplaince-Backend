from django.db import models
from .base import BaseModel


class VehicleStopage(BaseModel):
    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.CASCADE,
        related_name='stopages'
    )

    position_id = models.IntegerField(db_index=True)

    stay_time = models.DurationField()

    enter_time = models.DateTimeField()
    exit_time = models.DateTimeField()
    device_time = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=['vehicle', 'position_id']),
        ]

    def __str__(self):
        return f"{self.vehicle} - {self.enter_time}"
