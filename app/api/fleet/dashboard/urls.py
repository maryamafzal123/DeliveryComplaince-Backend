from django.urls import path
from .views import FleetDashboardView, FleetDevicesView

urlpatterns = [
    path('', FleetDashboardView.as_view(), name='fleet-dashboard'),
    path('devices/', FleetDevicesView.as_view(), name='fleet-devices'),
]
