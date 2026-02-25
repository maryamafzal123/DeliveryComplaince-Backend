from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from .base import BaseModel

DISPATCH_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('in_progress', 'In Progress'),
    ('delivered', 'Delivered'),
    ('failed', 'Failed'),
]

class CsvImportDispatch(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='csv_dispatches'
    )

    csv_dispatch_id = models.CharField(max_length=100)
    csv_dispatch_created_on = models.DateTimeField()
    csv_expected_delivery = models.DateTimeField()
    
    csv_outlet_id = models.IntegerField(validators=[MinValueValidator(0)])
    csv_outlet_name = models.CharField(max_length=255)
    
    csv_lat = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    csv_lng = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    
    csv_vehicle_id = models.IntegerField(validators=[MinValueValidator(0)])
    csv_vehicle_no = models.CharField(max_length=50)
    
    csv_distributor_id = models.IntegerField(validators=[MinValueValidator(0)])
    csv_distributor_name = models.CharField(max_length=255)

    def __str__(self):
        return f"CsvDispatch {self.csv_dispatch_id}"


class Dispatch(BaseModel):
    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.CASCADE,
        related_name='dispatches'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='dispatches'
    )

    client_dispatch_id = models.CharField(max_length=100)
    client_dispatch_created_on = models.DateTimeField()
    client_expected_delivery = models.DateTimeField()
    
    outlet_id = models.IntegerField(validators=[MinValueValidator(0)])
    distributor_id = models.IntegerField(validators=[MinValueValidator(0)])
    
    status = models.CharField(max_length=50, choices= DISPATCH_STATUS_CHOICES)
    delivered_at = models.DateTimeField(null=True, blank=True)
    dispatched_traccar_geofence_id = models.IntegerField(null=True, blank=True,validators=[MinValueValidator(0)])
    
    class Meta:
        indexes = [
            models.Index(fields=['outlet_id']),
            models.Index(fields=['distributor_id']),
            models.Index(fields=['client_expected_delivery']),
            models.Index(fields=['status']),
            models.Index(fields=['client_dispatch_id']),

        ]
    def __str__(self):
        return f"Dispatch {self.client_dispatch_id}"


class DispatchCron(BaseModel):
    d_id = models.IntegerField(validators=[MinValueValidator(0)])
    
    dispatch = models.ForeignKey(
        Dispatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cronjobs'
    )

    dispatch_created = models.DateTimeField()
    dispatch_expected = models.DateTimeField()
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    dist_id = models.IntegerField(validators=[MinValueValidator(0)])
    dist_name = models.CharField(max_length=255)
    
    outlet_id = models.IntegerField(validators=[MinValueValidator(0)])
    outlet_name = models.CharField(max_length=255)
    
    veh_id = models.IntegerField(validators=[MinValueValidator(0)])
    veh_name = models.CharField(max_length=100)
    
    status = models.CharField(max_length=50, choices=DISPATCH_STATUS_CHOICES)
    is_unscheduled = models.BooleanField(default=False)
    
    out_lat = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    out_lng = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    dist_lat = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    dist_lng = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    
    stay_time = models.DurationField(null=True, blank=True)
    unscheduled_ref_dispatch_id = models.IntegerField(null=True, blank=True,validators=[MinValueValidator(0)])
    
    class Meta:
        indexes = [
            models.Index(fields=['dispatch_created']),
            models.Index(fields=['dispatch_expected']),
            models.Index(fields=['outlet_id']),
            models.Index(fields=['status']),
            models.Index(fields=['veh_id']),
            models.Index(fields=['dist_id']),
            models.Index(fields=['unscheduled_ref_dispatch_id']),
        ]
        
    def __str__(self):
        return f"DispatchCron {self.id}"
