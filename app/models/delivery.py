from django.db import models
from .base import BaseModel
from django.conf import settings


class Delivery(BaseModel):
    client_delivery_id = models.CharField(max_length=100)
    client_created_on = models.DateTimeField()
    client_delivered_on = models.DateTimeField(null=True, blank=True)

    distributor_id = models.IntegerField()

    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.CASCADE
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    delivered_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=50)
    delivered_traccer_geofence_id = models.IntegerField(null=True, blank=True)
    
    def __str__(self):
        return f"Delivery {self.id}"

class DeliveryCronjob(BaseModel):
    delivery = models.ForeignKey(
        Delivery,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cronjobs'
    )

    client_delivery_id = models.CharField(max_length=100)
    client_created_on = models.DateTimeField()

    distributor_id = models.IntegerField()

    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cronjobs'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='delivery_cronjobs'
    )

    delivered_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=50, db_index=True)

    name = models.CharField(max_length=100)
    type = models.CharField(max_length=50)

    dlat = models.FloatField(null=True, blank=True)
    dlng = models.FloatField(null=True, blank=True)
    geofence_id = models.IntegerField(null=True, blank=True)

    vehicle_traccar_name = models.CharField(max_length=100, null=True, blank=True)
    vehicle_name = models.CharField(max_length=100, null=True, blank=True)
    vehicle_traccar_id = models.IntegerField(null=True, blank=True)

    fromDateTime = models.DateTimeField(null=True, blank=True)
    toDateTime = models.DateTimeField(null=True, blank=True)

    counts = models.IntegerField(default=0)

    def __str__(self):
        return f"Cronjob {self.id}"

class DeliveryStop(BaseModel):
    vehicle_traccar_id = models.IntegerField()

    delivery = models.ForeignKey(
        Delivery,
        on_delete=models.CASCADE,
        related_name='stops'
    )

    duration = models.DurationField()
    startTime = models.DateTimeField()
    endTime = models.DateTimeField()

    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self):
        return f"Stop {self.id}"



class CsvImportDelivery(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='csv_import_deliveries'
    )

    csv_delivery_id = models.CharField(max_length=100)
    csv_created_on = models.DateTimeField()
    csv_delivered_on = models.DateTimeField(null=True, blank=True)
    
    csv_distributor_id = models.IntegerField()
    csv_vehicle_no = models.CharField(max_length=50)
    csv_distributor_name = models.CharField(max_length=255)
    
    csv_lat = models.FloatField()
    csv_lng = models.FloatField()
    
    isUpdated = models.BooleanField(default=False)
    

    def __str__(self):
        return f"CsvImportDelivery {self.csv_delivery_id}"
