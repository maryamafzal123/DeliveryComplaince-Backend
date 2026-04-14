from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService


class FleetDashboardView(APIView):
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        # 1. Get all devices (vehicles)
        devices_response = TraccarService.get_devices()
        devices = devices_response.get("data", []) if devices_response["success"] else []

        # 2. Get live positions
        positions_response = TraccarService.get_positions()
        positions = positions_response.get("data", []) if positions_response["success"] else []

        # 3. Get groups for this user
        traccar_id = request.user.traccar_id
        groups_response = TraccarService.get_groups(user_id=traccar_id)
        groups = groups_response.get("data", []) if groups_response["success"] else []

        # 4. Build positions lookup by deviceId
        positions_map = {}
        for pos in positions:
            positions_map[pos.get("deviceId")] = pos

        # 5. Attach position to each device
        for device in devices:
            device_id = device.get("id")
            device["position"] = positions_map.get(device_id, None)

        return Response({
            "success": True,
            "devices": devices,
            "groups": groups,
            "positions": positions,
        }, status=status.HTTP_200_OK)