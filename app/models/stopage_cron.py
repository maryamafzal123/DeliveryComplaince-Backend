from django.db import models
from .base import BaseModel


class StopageCron(BaseModel):
    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.CASCADE,
        related_name='stopage_crons',
        db_index=True
    )

    longitude = models.FloatField()
    latitude = models.FloatField()

    start_date_time = models.DateTimeField()
    end_date_time = models.DateTimeField()

    time_difference = models.DurationField()

    def __str__(self):
        return f"StopageCron {self.id}"
