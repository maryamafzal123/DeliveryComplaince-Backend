from django.urls import path
from .views import AdminUserListCreateView, AdminUserDetailView

urlpatterns = [
    path('', AdminUserListCreateView.as_view(), name='admin-user-list-create'),
    path('<uuid:pk>/', AdminUserDetailView.as_view(), name='admin-user-detail'),
]