from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from .base import BaseModel


class StopageCron(BaseModel):
    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.CASCADE,
        related_name='stopage_crons',
        db_index=True
    )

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

    start_date_time = models.DateTimeField()
    end_date_time = models.DateTimeField()
    time_difference = models.DurationField()

    def __str__(self):
        return f"StopageCron {self.id}"