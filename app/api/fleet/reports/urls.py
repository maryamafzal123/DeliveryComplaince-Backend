from django.urls import path
from .views import (
    FleetTripReportView,
    FleetStopReportView,
    FleetSummaryReportView,
    FleetRouteView,
)
from .overspeed import FleetOverspeedReportView  

urlpatterns = [
    path('trips/', FleetTripReportView.as_view(), name='fleet-trips'),
    path('stops/', FleetStopReportView.as_view(), name='fleet-stops'),
    path('summary/', FleetSummaryReportView.as_view(), name='fleet-summary'),
    path('route/', FleetRouteView.as_view(), name='fleet-route'),
    path('overspeed/', FleetOverspeedReportView.as_view(), name='fleet-overspeed'),
 ]