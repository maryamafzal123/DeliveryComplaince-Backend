"""
Fleet Movement Report
Detects vehicle movement periods using motion + ignition attributes.

Logic:
1. Fetch all GPS positions (route) for time range
2. Sort positions by deviceTime
3. Check motion AND ignition attributes:
   - motion=True AND ignition=True  → movement started
   - motion=False OR ignition=False → movement ended
4. Calculate duration of each movement period

Difference from Activity Report:
   Activity  → uses io332 sensor (equipment/pump ON/OFF)
   Movement  → uses motion + ignition (vehicle physically driving)
"""

from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class FleetMovementReportView(APIView):
    """
    Movement Report - Detects vehicle movement periods.

    Uses motion + ignition attributes from GPS positions.
    Movement starts when: motion=True AND ignition=True
    Movement ends when:   motion=False OR ignition=False

    Endpoint: GET /api/fleet/reports/movement/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "deviceName": "Truck-001",
            "totalMovements": 5,
            "totalDuration": 7200,    // total seconds in motion
            "movements": [
                {
                    "startTime": "2024-04-18T10:15:00",
                    "endTime":   "2024-04-18T11:30:00",
                    "duration":  4500    // seconds
                },
                ...
            ]
        }
    """
    permission_classes = [IsFleetOrPepsi]

    @extend_schema(
        parameters=[
            OpenApiParameter(name='deviceId', type=OpenApiTypes.INT, required=True),
            OpenApiParameter(name='from', type=OpenApiTypes.STR, required=True),
            OpenApiParameter(name='to', type=OpenApiTypes.STR, required=True),
        ]
    )
    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_id or not from_time or not to_time:
            return Response(
                {"success": False, "error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
        except ValueError:
            return Response(
                {"success": False, "error": "deviceId must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Date validation & swap if reversed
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

        # 1. Get device name
        device_response = TraccarService.get_devices(device_id=device_id)
        devices = device_response.get("data", []) if device_response["success"] else []
        device = devices[0] if devices else {}
        device_name = device.get("name", "Unknown")

        # 2. Fetch all GPS positions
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

        if not positions:
            return Response({
                "success": True,
                "deviceName": device_name,
                "totalMovements": 0,
                "totalDuration": 0,
                "movements": [],
                "message": "No GPS data found for this vehicle in the selected range."
            })

        # 3. Sort positions by deviceTime (Laravel: ksort by strtotime)
        positions.sort(key=lambda p: p.get("deviceTime", ""))

        # 4. Detect movement periods
        movements = self._detect_movements(positions)

        # 5. Calculate total duration
        total_duration = sum(m["duration"] for m in movements)

        return Response({
            "success": True,
            "deviceName": device_name,
            "totalMovements": len(movements),
            "totalDuration": total_duration,
            "movements": movements,
        })

    def _detect_movements(self, positions: list) -> list:
        """
        Detect movement periods from GPS positions.

        Laravel logic:
        - motion=True AND ignition=True  → start movement
        - motion=False OR ignition=False → end movement

        Both motion and ignition must be present in position attributes.
        """
        movements = []
        current_movement = {}
        is_moving = False
        last_position = None

        for position in positions:
            attributes = position.get("attributes", {})

            # Skip positions without both motion and ignition attributes
            if "motion" not in attributes or "ignition" not in attributes:
                continue

            motion = attributes.get("motion", False)
            ignition = attributes.get("ignition", False)

            device_time = position.get("deviceTime", "")
            formatted_time = self._format_time(device_time)

            # Movement started: motion=True AND ignition=True
            if motion and ignition and not is_moving:
                current_movement = {
                    "startTime": formatted_time,
                }
                is_moving = True

            # Movement ended: motion=False OR ignition=False
            if is_moving and (not motion or not ignition):
                current_movement["endTime"] = formatted_time
                current_movement["duration"] = self._calculate_duration(
                    current_movement["startTime"],
                    current_movement["endTime"]
                )
                movements.append(current_movement.copy())
                current_movement = {}
                is_moving = False

            last_position = position

        # If still moving at end of range, close the last movement
        if is_moving and last_position and current_movement:
            last_time = self._format_time(last_position.get("deviceTime", ""))
            current_movement["endTime"] = last_time
            current_movement["duration"] = self._calculate_duration(
                current_movement["startTime"],
                current_movement["endTime"]
            )
            movements.append(current_movement.copy())

        return movements

    def _format_time(self, device_time: str) -> str:
        """Clean timestamp — remove milliseconds and timezone."""
        if not device_time:
            return ""
        return device_time.split('.')[0].split('+')[0]

    def _calculate_duration(self, start_time: str, end_time: str) -> int:
        """Calculate duration in seconds between two timestamps."""
        try:
            start_dt = datetime.fromisoformat(
                start_time.replace('Z', '+00:00').replace(' ', 'T')
            )
            end_dt = datetime.fromisoformat(
                end_time.replace('Z', '+00:00').replace(' ', 'T')
            )
            return int(abs((end_dt - start_dt).total_seconds()))
        except Exception:
            return 0
