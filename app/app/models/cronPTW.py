from django.db import models
from django.conf import settings
from .base import BaseModel

class CronPTW(BaseModel): 
    device_id = models.CharField(max_length=255)
    device_name = models.CharField(max_length=255)
    enter_geofence_name = models.CharField(max_length=255)
    exit_geofence_name = models.CharField(max_length=255)
    enter_time = models.DateTimeField()
    exit_time = models.DateTimeField()
    enter_position_id = models.CharField(max_length=255)
    exit_position_id = models.CharField(max_length=255)
    time_difference = models.IntegerField()
    odometer_difference = models.FloatField()
    enter_geofence_id = models.CharField(max_length=255)
    exit_geofence_id = models.CharField(max_length=255)
    
    class Meta:
        indexes = [
            models.Index(
                fields=[
                    "device_id","enter_position_id","enter_geofence_id","exit_geofence_id",]),
            ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "device_id","enter_position_id","enter_geofence_id","exit_geofence_id",],  name="unique_cron_ptw_trip")
        ]
    def __str__(self):
       return f"{self.device_name} | {self.enter_time} → {self.exit_time}"
