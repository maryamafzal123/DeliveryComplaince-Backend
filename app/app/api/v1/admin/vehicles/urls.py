from django.urls import path
from .views import AdminVehicleListCreateView, AdminVehicleDetailView, AdminVehicleTraccarDevicesView

urlpatterns = [
    path('traccar-devices/', AdminVehicleTraccarDevicesView.as_view(), name='admin-vehicle-traccar-devices'),
    path('', AdminVehicleListCreateView.as_view(), name='admin-vehicle-list-create'),
    path('<int:pk>/', AdminVehicleDetailView.as_view(), name='admin-vehicle-detail'),
]
