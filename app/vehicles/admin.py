from django.contrib import admin

# Register your models here.
# Models will be imported from app.models package when implemented
# Example:
# from app.models import Vehicle
# 
# @admin.register(Vehicle)
# class VehicleAdmin(admin.ModelAdmin):
#     pass

from django.contrib import admin
from app.models import Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('type', 'traccar_vehicle_id', 'client_vehicle_no', 'created_at')
    search_fields = ('client_vehicle_no', 'traccar_vehicle_name')
