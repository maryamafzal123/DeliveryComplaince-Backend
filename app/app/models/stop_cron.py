from django.db import models
from .base import BaseModel
from django.core.validators import MinValueValidator, MaxValueValidator


class StopCron(BaseModel):
    
    deviceId = models.CharField(max_length=100, db_index=True)
    deviceTime = models.DateTimeField(db_index=True)


    latitude = models.FloatField(
        validators=[
            MinValueValidator(-90),  
            MaxValueValidator(90)   
        ]
    )
    longitude = models.FloatField(
        validators=[
            MinValueValidator(-180),  
            MaxValueValidator(180)    
        ]
    )


    diff = models.DurationField()

    stopage_start_time = models.DateTimeField()
    stopage_end_time = models.DateTimeField()

    def __str__(self):
        return f"StopCron {self.id}"
