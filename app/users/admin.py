from django.contrib import admin
from app.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'name', 'traccar_id', 'created_at')
    search_fields = ('username', 'email', 'name')
