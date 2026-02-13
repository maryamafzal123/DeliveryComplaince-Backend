from django.contrib import admin
from app.models.delivery import CsvImportDelivery
from app.models.dispatch import CsvImportDispatch

@admin.register(CsvImportDelivery)
class CsvImportDeliveryAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'csv_delivery_id', 'user', 'csv_distributor_name', 
        'csv_vehicle_no', 'csv_created_on', 'csv_delivered_on', 'isUpdated'
    )
    search_fields = ('csv_delivery_id', 'csv_vehicle_no', 'csv_distributor_name', 'user__username')
    list_filter = ('csv_created_on', 'csv_delivered_on', 'isUpdated')
    ordering = ('-csv_created_on',)


@admin.register(CsvImportDispatch)
class CsvImportDispatchAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'csv_dispatch_id', 'user', 'csv_distributor_name', 
        'csv_vehicle_no', 'csv_outlet_name', 'csv_dispatch_created_on', 'csv_expected_delivery'
    )
    search_fields = ('csv_dispatch_id', 'csv_vehicle_no', 'csv_distributor_name', 'csv_outlet_name', 'user__username')
    list_filter = ('csv_dispatch_created_on', 'csv_expected_delivery')
    ordering = ('-csv_dispatch_created_on',)
