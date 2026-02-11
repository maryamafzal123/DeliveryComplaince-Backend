from django.contrib import admin
from app.models import Unit


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'client_id', 'latitude', 'longitude', 'created_at')
    search_fields = ('name', 'client_id', 'type')
