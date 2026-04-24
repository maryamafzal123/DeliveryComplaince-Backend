from django.urls import path, include

urlpatterns = [
    path('dashboard/', include('app.api.fleet.dashboard.urls')),
    path('reports/', include('app.api.fleet.reports.urls')),
]