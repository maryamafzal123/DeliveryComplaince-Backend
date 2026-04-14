from django.urls import path
from .views import AdminRoleListCreateView, AdminRoleDetailView

urlpatterns = [
    path('', AdminRoleListCreateView.as_view(), name='admin-role-list-create'),
    path('<int:pk>/', AdminRoleDetailView.as_view(), name='admin-role-detail'),
]
