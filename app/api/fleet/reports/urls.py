from django.urls import path
from .views import (
    FleetTripReportView,
    FleetStopReportView,
    FleetSummaryReportView,
    FleetRouteView,
)
from .overspeed import FleetOverspeedReportView
from .activity import FleetActivityReportView
from .speed import FleetSpeedReportView
from .driver_safety import FleetDriverSafetyView
from .movement import FleetMovementReportView
from .idle import FleetIdleReportView
from .idle_chart import FleetIdleChartView
from .poi import FleetPoiReportView
from .detail_trip import FleetDetailTripView

urlpatterns = [
    path('trips/', FleetTripReportView.as_view(), name='fleet-trips'),
    path('stops/', FleetStopReportView.as_view(), name='fleet-stops'),
    path('summary/', FleetSummaryReportView.as_view(), name='fleet-summary'),
    path('route/', FleetRouteView.as_view(), name='fleet-route'),
    path('overspeed/', FleetOverspeedReportView.as_view(), name='fleet-overspeed'),
    path('activity/', FleetActivityReportView.as_view(), name='fleet-activity'),
    path('speed/', FleetSpeedReportView.as_view(), name='fleet-speed'),
    path('driver-safety/', FleetDriverSafetyView.as_view(), name='fleet-driver-safety'),
    path('movement/', FleetMovementReportView.as_view(), name='fleet-movement'),
    path('idle/', FleetIdleReportView.as_view(), name='fleet-idle'),
    path('idle-chart/', FleetIdleChartView.as_view(), name='fleet-idle-chart'),
    path('poi/', FleetPoiReportView.as_view(), name='fleet-poi'),
    path('detail-trips/', FleetDetailTripView.as_view(), name='fleet-detail-trips'),
]
