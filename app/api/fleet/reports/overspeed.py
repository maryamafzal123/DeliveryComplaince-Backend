"""
Fleet Overspeed Report
Detects and reports speed violations for vehicles.

Logic:
1. Fetch all GPS positions (route) for time range
2. Determine speed limit (override > device attr > default 70 km/h)
3. Detect violations using state machine
4. Calculate max speed, distance, and duration per violation

Note on geocoding:
    startLocation is intentionally not reverse-geocoded here.
    With 100+ violations, geocoding all of them sequentially or in parallel
    causes Nominatim rate-limit failures and 200s+ response times.
    The frontend should geocode on demand (e.g. when user clicks a violation row).
    startLat and startLng are always returned for this purpose.
"""

import math
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class FleetOverspeedReportView(APIView):
    """
    Overspeed Report - Shows speed violations for a vehicle.

    Endpoint: GET /api/v1/fleet/reports/overspeed/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)
        - speedLimit: Override speed limit in km/h (optional, default: auto-detect)

    Returns:
        {
            "success": true,
            "violations": [
                {
                    "startTime": "2024-04-20T10:15:00Z",
                    "endTime": "2024-04-20T10:22:00Z",
                    "startLat": 31.5204,
                    "startLng": 74.3587,
                    "distance": 5200,
                    "duration": 420,
                    "maxSpeed": 95,
                    "speedLimit": 70,
                    "deviceName": "Truck-001"
                },
                ...
            ],
            "speedLimit": 70,
            "deviceName": "Truck-001"
        }
    """
    permission_classes = [IsFleetOrPepsi]

    @extend_schema(
        parameters=[
            OpenApiParameter(name='deviceId', type=OpenApiTypes.INT, required=True),
            OpenApiParameter(name='from', type=OpenApiTypes.STR, required=True),
            OpenApiParameter(name='to', type=OpenApiTypes.STR, required=True),
            OpenApiParameter(name='speedLimit', type=OpenApiTypes.INT, required=False),
        ]
    )
    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")
        speed_limit_override = request.query_params.get("speedLimit")

        if not device_id or not from_time or not to_time:
            return Response(
                {"success": False, "error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
            if from_dt > to_dt:
                from_time, to_time = to_time, from_time
        except ValueError:
            return Response(
                {"success": False, "error": "Invalid datetime format. Use ISO 8601."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
        except ValueError:
            return Response(
                {"success": False, "error": "deviceId must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        device_response = TraccarService.get_devices(device_id=device_id)
        if not device_response["success"]:
            return Response(
                {"success": False, "error": "Failed to fetch device details."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        devices = device_response.get("data", [])
        device = devices[0] if devices else {}

        if not device:
            return Response(
                {"success": False, "error": "Device not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        speed_limit = self._determine_speed_limit(device, speed_limit_override)

        route_response = TraccarService.get_report_route(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )

        if not route_response["success"]:
            return Response(
                {"success": False, "error": "Failed to fetch route data."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        positions = route_response.get("data", [])

        if len(positions) < 2:
            return Response({
                "success": True,
                "violations": [],
                "speedLimit": speed_limit,
                "deviceName": device.get("name", "Unknown"),
                "message": "Not enough GPS data to detect violations."
            })

        device_name = device.get("name", "Unknown")
        processed_positions = self._process_positions(positions, device_name)
        violations = self._detect_violations(processed_positions, speed_limit)

        return Response({
            "success": True,
            "violations": violations,
            "speedLimit": speed_limit,
            "deviceName": device_name,
        })

    def _determine_speed_limit(self, device: dict, override: str) -> int:
        """
        Priority:
        1. User override (from query param)
        2. Device attribute (speedLimit in knots → km/h)
        3. Default: 70 km/h
        """
        if override:
            try:
                override_int = int(override)
                if override_int > 0:
                    return override_int
            except ValueError:
                pass

        attributes = device.get("attributes", {})
        if "speedLimit" in attributes:
            try:
                knots = float(attributes["speedLimit"])
                return math.ceil(knots * 1.852)
            except (ValueError, TypeError):
                pass

        return 70

    def _process_positions(self, positions: list, device_name: str) -> list:
        """
        Extract relevant fields and convert speeds from knots to km/h.
        Laravel formula: abs(ceil((speed * 1.852) - 0.5))
        """
        processed = []

        for pos in positions:
            speed_knots = pos.get("speed", 0) or 0
            speed_kmh = abs(math.ceil((speed_knots * 1.852) - 0.5))

            device_time = pos.get("deviceTime") or pos.get("serverTime")
            if not device_time:
                continue

            try:
                timestamp = datetime.fromisoformat(device_time.replace('Z', '+00:00')).timestamp()
            except Exception:
                timestamp = 0

            processed.append({
                "positionId": pos.get("id"),
                "deviceName": device_name,
                "serverTime": device_time,
                "strtotime": timestamp,
                "latitude": pos.get("latitude", 0),
                "longitude": pos.get("longitude", 0),
                "distance": pos.get("attributes", {}).get("totalDistance", 0),
                "speed": speed_kmh
            })

        return processed

    def _detect_violations(self, positions: list, speed_limit: int) -> list:
        """
        State machine to detect overspeed violations.

        - Start violation when speed exceeds limit
        - Track max speed throughout violation
        - End violation when speed drops back to/below limit
        - Calculate distance (meters) and duration (seconds) per violation
        """
        violations = []
        current_violation = {}
        is_overspeeding = False

        for position in positions:
            speed = position["speed"]

            # Start new violation
            if speed > speed_limit and not is_overspeeding:
                current_violation = {
                    "startTime": position["serverTime"],
                    "startLat": position["latitude"],
                    "startLng": position["longitude"],
                    "distance": position["distance"],
                    "duration": position["strtotime"],
                    "maxSpeed": position["speed"],
                    "deviceName": position["deviceName"],
                    "speedLimit": speed_limit
                }
                is_overspeeding = True

            # Update max speed during violation
            if is_overspeeding and speed > current_violation["maxSpeed"]:
                current_violation["maxSpeed"] = speed

            # End violation
            if speed <= speed_limit and is_overspeeding:
                current_violation["endTime"] = position["serverTime"]

                distance_delta = abs(position["distance"] - current_violation["distance"])
                current_violation["distance"] = round(distance_delta)

                duration_delta = abs(position["strtotime"] - current_violation["duration"])
                current_violation["duration"] = int(duration_delta)

                violations.append(current_violation.copy())
                current_violation = {}
                is_overspeeding = False

        return violations