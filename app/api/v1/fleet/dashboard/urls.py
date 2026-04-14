from django.urls import path
from .views import FleetDashboardView

urlpatterns = [
    path('', FleetDashboardView.as_view(), name='fleet-dashboard'),
]