from django.contrib import admin
from app.models.dispatch import Dispatch, DispatchCron

@admin.register(Dispatch)
class DispatchAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'client_dispatch_id', 'user', 'vehicle', 
        'outlet_id', 'distributor_id', 'status', 
        'client_dispatch_created_on', 'client_expected_delivery', 'delivered_at'
    )
    search_fields = (
        'client_dispatch_id', 'user__username', 'vehicle__id', 'outlet_id', 'distributor_id'
    )
    list_filter = ('status', 'client_dispatch_created_on', 'client_expected_delivery')
    ordering = ('-client_dispatch_created_on',)


@admin.register(DispatchCron)
class DispatchCronAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'dispatch', 'dist_name', 'outlet_name', 'veh_name',
        'status', 'is_unscheduled', 'dispatch_created', 'dispatch_expected', 'delivered_at'
    )
    search_fields = (
        'dispatch__client_dispatch_id', 'dist_name', 'outlet_name', 'veh_name'
    )
    list_filter = ('status', 'is_unscheduled', 'dispatch_created', 'dispatch_expected')
    ordering = ('-dispatch_created',)
