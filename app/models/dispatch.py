from django.db import models
from django.conf import settings
from .base import BaseModel


class CsvImportDispatch(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='csv_dispatches'
    )

    csv_dispatch_id = models.CharField(max_length=100)
    csv_dispatch_created_on = models.DateTimeField()
    csv_expected_delivery = models.DateTimeField()
    
    csv_outlet_id = models.IntegerField()
    csv_outlet_name = models.CharField(max_length=255)
    
    csv_lat = models.FloatField()
    csv_lng = models.FloatField()
    
    csv_vehicle_id = models.IntegerField()
    csv_vehicle_no = models.CharField(max_length=50)
    
    csv_distributor_id = models.IntegerField()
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
    
    outlet_id = models.IntegerField()
    distributor_id = models.IntegerField()
    
    status = models.CharField(max_length=50)
    delivered_at = models.DateTimeField(null=True, blank=True)
    dispatched_traccer_geofence_id = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"Dispatch {self.client_dispatch_id}"


class DispatchCron(BaseModel):
    d_id = models.IntegerField()
    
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
    
    dist_id = models.IntegerField()
    dist_name = models.CharField(max_length=255)
    
    outlet_id = models.IntegerField()
    outlet_name = models.CharField(max_length=255)
    
    veh_id = models.IntegerField()
    veh_name = models.CharField(max_length=100)
    
    status = models.CharField(max_length=50)
    is_unscheduled = models.BooleanField(default=False)
    
    out_lat = models.FloatField()
    out_lng = models.FloatField()
    dist_lat = models.FloatField()
    dist_lng = models.FloatField()
    
    stay_time = models.DurationField(null=True, blank=True)
    unscheduled_ref_dispatch_id = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"DispatchCron {self.id}"
