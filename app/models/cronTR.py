from django.db import models
from django.conf import settings
from .base import BaseModel


class CronTR(BaseModel):  
    device_id = models.CharField(max_length=255)
    device_name = models.CharField(max_length=255)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    max_speed = models.FloatField()
    avg_speed = models.FloatField()
    total_distance = models.FloatField()
    total_time = models.IntegerField()

    class Meta:
        indexes = [
            models.Index(
                fields=["device_id", "start_time", "end_time"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["device_id", "start_time", "end_time"],
                name="unique_cron_tr_trip"
            )
        ]

    def __str__(self):
        return f"{self.device_name} | {self.start_time} → {self.end_time}"