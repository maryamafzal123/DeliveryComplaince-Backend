from django.db import models
from .base import BaseModel


class Vehicle(BaseModel):
    type = models.CharField(max_length=100, db_index=True)

    traccar_vehicle_id = models.CharField(max_length=255, null=True, blank=True)
    traccar_vehicle_name = models.CharField(max_length=255, null=True, blank=True)

    client_vehicle_no = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    client_vehicle_id = models.CharField(max_length=255, null=True, blank=True)
    
    group_types = models.ManyToManyField('GroupType', related_name='vehicles', blank=True)
    units = models.ManyToManyField('Unit', related_name='vehicles', blank=True)
