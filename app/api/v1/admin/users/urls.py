from django.urls import path
from .views import AdminUserListCreateView, AdminUserDetailView, AdminUserRestoreView

urlpatterns = [
    path('', AdminUserListCreateView.as_view(), name='admin-user-list-create'),
    path('<uuid:pk>/', AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('<uuid:pk>/restore/', AdminUserRestoreView.as_view(), name='admin-user-restore'),
]