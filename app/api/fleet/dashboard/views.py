from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService


class FleetDashboardView(APIView):
    """
    Fleet Dashboard - Main view for fleet users (non-Pepsi).

    Returns:
        - All devices (vehicles/trucks)
        - Live GPS positions
        - Groups (vehicle groups)
        - Geofences organized by group

    Endpoint: GET /api/fleet/dashboard/
    """
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        traccar_id = request.user.traccar_id

        # 1. Get all devices (vehicles)
        devices_response = TraccarService.get_devices()
        devices = devices_response.get("data", []) if devices_response["success"] else []

        # 2. Get live positions
        positions_response = TraccarService.get_positions()
        positions = positions_response.get("data", []) if positions_response["success"] else []

        # 3. Get groups for this user
        groups_response = TraccarService.get_groups(user_id=traccar_id)
        groups = groups_response.get("data", []) if groups_response["success"] else []

        # 4. Get geofences by group
        all_geofences = []
        geofences_by_group = {}

        for group in groups:
            group_id = group.get("id")
            geo_response = TraccarService.get_geofences_by_group(group_id)

            if geo_response["success"]:
                group_geofences = geo_response.get("data", [])
                geofences_by_group[group_id] = group_geofences
                all_geofences.extend(group_geofences)

        # 5. Build positions lookup by deviceId
        positions_map = {}
        for pos in positions:
            positions_map[pos.get("deviceId")] = pos

        # 6. Build groups lookup by groupId
        groups_map = {}
        for group in groups:
            groups_map[group.get("id")] = group.get("name")

        # 7. Attach position and group name to each device
        for device in devices:
            device_id = device.get("id")
            group_id = device.get("groupId")

            device["position"] = positions_map.get(device_id, None)
            device["groupName"] = groups_map.get(group_id, "Ungrouped")

        return Response({
            "success": True,
            "devices": devices,
            "groups": groups,
            "positions": positions,
            "geofences": all_geofences,
            "geofencesByGroup": geofences_by_group,
        }, status=status.HTTP_200_OK)


class FleetDevicesView(APIView):
    """
    Lightweight devices list - only returns device id and name.
    Used by report pages for the vehicle dropdown.
    Much faster than the full dashboard endpoint.

    Endpoint: GET /api/fleet/devices/
    """
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        devices_response = TraccarService.get_devices()
        devices = devices_response.get("data", []) if devices_response["success"] else []

        # Return only what the dropdown needs
        lightweight = [
            {"id": d.get("id"), "name": d.get("name")}
            for d in devices
        ]

        return Response({
            "success": True,
            "devices": lightweight,
        }, status=status.HTTP_200_OK)
