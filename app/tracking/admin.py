from django.contrib import admin
from app.models.obd import Obd
from app.models.cronTR import CronTR
from app.models.cronPTW import CronPTW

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

