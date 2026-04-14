from django.urls import path, include

urlpatterns = [
    path('users/', include('app.api.v1.admin.users.urls')),
    path('vehicles/', include('app.api.v1.admin.vehicles.urls')),
    path('roles/', include('app.api.v1.admin.roles.urls')),
    path('dashboard/', include('app.api.v1.admin.dashboard.urls')),
]
