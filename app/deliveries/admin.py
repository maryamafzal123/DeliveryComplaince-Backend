from django.contrib import admin
from app.models.delivery import Delivery, DeliveryCronjob, DeliveryStop

@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'client_delivery_id', 'distributor_id', 'vehicle', 
        'user', 'status', 'delivered_at', 'client_created_on'
    )
    search_fields = ('client_delivery_id', 'vehicle__id', 'user__username')
    list_filter = ('status', 'distributor_id', 'client_created_on')
    ordering = ('-client_created_on',)


@admin.register(DeliveryCronjob)
class DeliveryCronjobAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'name', 'type', 'delivery', 'vehicle', 'user', 
        'status', 'fromDateTime', 'toDateTime', 'counts'
    )
    search_fields = ('name', 'type', 'delivery__client_delivery_id', 'vehicle_name')
    list_filter = ('status', 'type', 'client_created_on')
    ordering = ('-client_created_on',)


@admin.register(DeliveryStop)
class DeliveryStopAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'delivery', 'vehicle_traccar_id', 'startTime', 
        'endTime', 'duration', 'latitude', 'longitude'
    )
    search_fields = ('delivery__client_delivery_id', 'vehicle_traccar_id')
    list_filter = ('startTime', 'endTime')
    ordering = ('-startTime',)

