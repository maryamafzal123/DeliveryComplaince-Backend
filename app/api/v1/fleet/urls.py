from django.urls import path, include

urlpatterns = [
    path('dashboard/', include('app.api.v1.fleet.dashboard.urls')),
    path('reports/', include('app.api.v1.fleet.reports.urls')),
]