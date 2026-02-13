from django.contrib import admin
from app.models.vehicle_stopage import VehicleStopage
from app.models.stopage_cron import StopageCron
from app.models.stop_cron import StopCron
from app.models.traccar_vehicle_geofence import TraccarVehicleGeofence

@admin.register(VehicleStopage)
class VehicleStopageAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'position_id', 'enter_time', 'exit_time')
    search_fields = ('vehicle__client_vehicle_no',)
    list_filter = ('enter_time',)


@admin.register(StopageCron)
class StopageCronAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'start_date_time', 'end_date_time')
    search_fields = ('vehicle__client_vehicle_no',)
    list_filter = ('start_date_time',)


@admin.register(StopCron)
class StopCronAdmin(admin.ModelAdmin):
    list_display = ('deviceId', 'deviceTime', 'stopage_start_time', 'stopage_end_time')
    search_fields = ('deviceId',)


@admin.register(TraccarVehicleGeofence)
class TraccarVehicleGeofenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'traccar_vehicle_id', 'traccar_geofence_id')
    search_fields = ('traccar_vehicle_id',)
