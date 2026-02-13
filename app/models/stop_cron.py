from django.db import models
from .base import BaseModel


class StopCron(BaseModel):
    
    deviceId = models.CharField(max_length=100, db_index=True)
    deviceTime = models.DateTimeField(db_index=True)


    latitude = models.FloatField()
    longitude = models.FloatField()

    diff = models.DurationField()

    stopage_start_time = models.DateTimeField()
    stopage_end_time = models.DateTimeField()

    def __str__(self):
        return f"StopCron {self.id}"
