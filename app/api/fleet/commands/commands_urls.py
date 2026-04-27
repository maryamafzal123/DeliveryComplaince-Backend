from django.urls import path
from .commands import FleetCutOffStatusView, FleetCutOffTriggerView

urlpatterns = [
    path('cutoff-status/', FleetCutOffStatusView.as_view(), name='fleet-cutoff-status'),
    path('cutoff-trigger/', FleetCutOffTriggerView.as_view(), name='fleet-cutoff-trigger'),
]
