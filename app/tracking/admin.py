from django.contrib import admin
from app.models.obd import Obd
from app.models.cronTR import CronTR
from app.models.cronPTW import CronPTW
from app.models.vehicle_stopage import VehicleStopage
from app.models.stopage_cron import StopageCron
from app.models.stop_cron import StopCron
from app.models.traccar_vehicle_geofence import TraccarVehicleGeofence

@admin.register(Obd)
class ObdAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'unit', 'io', 'yaxis', 'description', 'created_at')
    search_fields = ('name', 'unit', 'io', 'yaxis')
    ordering = ('name',)


@admin.register(CronTR)
class CronTRAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'device_name', 'device_id', 'start_time', 'end_time', 
        'max_speed', 'avg_speed', 'total_distance', 'total_time'
    )
    search_fields = ('device_name', 'device_id')
    list_filter = ('start_time', 'end_time')
    ordering = ('-start_time',)


@admin.register(CronPTW)
class CronPTWAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'device_name', 'device_id', 'enter_geofence_name', 'exit_geofence_name',
        'enter_time', 'exit_time', 'time_difference', 'odometer_difference'
    )
    search_fields = ('device_name', 'device_id', 'enter_geofence_name', 'exit_geofence_name')
    list_filter = ('enter_time', 'exit_time')
    ordering = ('-enter_time',)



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
