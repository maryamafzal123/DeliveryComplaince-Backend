from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    path('admin/', admin.site.urls),
    # Feature-based URL includes
    path('', include('app.core.urls')),
    path('users/', include('app.users.urls')),
    path('vehicles/', include('app.vehicles.urls')),
    path('units/', include('app.units.urls')),
    path('dispatches/', include('app.dispatches.urls')),
    path('deliveries/', include('app.deliveries.urls')),
    path('tracking/', include('app.tracking.urls')),
    path('imports/', include('app.imports.urls')),
    path('api/auth/', include('app.users.urls')),
    
]
