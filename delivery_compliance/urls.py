from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('app.core.urls')),
    path('api/users/', include('app.users.urls')),
    path('api/vehicles/', include('app.vehicles.urls')),
    path('api/units/', include('app.units.urls')),
    path('api/dispatches/', include('app.dispatches.urls')),
    path('api/deliveries/', include('app.deliveries.urls')),
    path('api/tracking/', include('app.tracking.urls')),
    path('api/imports/', include('app.imports.urls')),
    path('api/admin/', include('app.api.v1.admin.urls')),
    path('api/fleet/', include('app.api.v1.fleet.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/docs/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc-ui'),
]