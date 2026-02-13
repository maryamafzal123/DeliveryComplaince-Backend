from django.db import models
from django.core.validators import RegexValidator
from .base import BaseModel


vehicle_no_validator = RegexValidator(
    regex=r'^[A-Za-z0-9\- ]+$',
    message='Vehicle number can contain letters, numbers, spaces and hyphens only.'
)

class Vehicle(BaseModel):
    type = models.CharField(max_length=100, db_index=True)

    traccar_vehicle_id = models.CharField(max_length=255, null=True, blank=True)
    traccar_vehicle_name = models.CharField(max_length=255, null=True, blank=True)

    client_vehicle_no = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        db_index=True,
        validators=[vehicle_no_validator]
    )

    client_vehicle_id = models.CharField(max_length=255, null=True, blank=True)
    
    group_types = models.ManyToManyField('GroupType', related_name='vehicles', blank=True)
    units = models.ManyToManyField('Unit', related_name='vehicles', blank=True)

    def __str__(self):
        return self.client_vehicle_no or self.traccar_vehicle_name or str(self.id)
