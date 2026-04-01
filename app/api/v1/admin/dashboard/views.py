from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from app.models import Vehicle, Delivery, Dispatch
from app.services.traccar import TraccarService
from .serializers import AdminDashboardStatsSerializer
from app.permissions import IsAdmin



User = get_user_model()


class AdminDashboardStatsView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="[Admin] Dashboard stats",
        description="DashboardController: fetches Traccar devices and groups using admin credentials, plus DB counts.",
        responses={200: AdminDashboardStatsSerializer},
    )
    def get(self, request):
        # Replicate PHP: gps::devices() and gps::groups()
        # PHP used pepsi/pepsi bot login — Django uses HTTP Basic Auth via TRACCAR_ADMIN_USER/PASS in settings
        devices_response = TraccarService.get_devices()
        groups_response = TraccarService.get_groups()

        stats = {
            'devices': devices_response.get('data', []) if devices_response['success'] else [],
            'groups': groups_response.get('data', []) if groups_response['success'] else [],
            'total_users': User.objects.count(),
            'total_vehicles': Vehicle.objects.count(),
            'total_roles': Group.objects.count(),
            'total_deliveries': Delivery.objects.count(),
            'total_dispatches': Dispatch.objects.count(),
        }
        return Response(AdminDashboardStatsSerializer(stats).data)
