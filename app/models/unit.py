from django.db import models
from .base import BaseModel


class Unit(BaseModel):
    name = models.CharField(max_length=255, db_index=True)
    description = models.CharField(max_length=255, null=True, blank=True)

    type = models.CharField(max_length=100, db_index=True)

    client_id = models.CharField(max_length=255, db_index=True)
    traccar_geofence_id = models.CharField(max_length=255, null=True, blank=True)

    latitude = models.FloatField()
    longitude = models.FloatField()
    group_types = models.ManyToManyField('GroupType', related_name='units', blank=True)

    def __str__(self):
        return self.name
