from django.urls import path, include

urlpatterns = [
    path('users/', include('app.api.admin.users.urls')),
    path('vehicles/', include('app.api.admin.vehicles.urls')),
    path('roles/', include('app.api.admin.roles.urls')),
    path('dashboard/', include('app.api.admin.dashboard.urls')),
]
