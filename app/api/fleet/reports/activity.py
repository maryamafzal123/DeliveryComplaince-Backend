"""
Fleet Activity Report
Detects activity periods for a vehicle based on io332 sensor.

Logic:
1. Fetch all GPS positions (route) for time range
2. For each position check io332 attribute (hex → binary → last bit)
3. Last bit = 1 → activity started
4. Last bit = 0 → activity ended
5. Calculate duration of each activity period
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


class FleetActivityReportView(APIView):
    """
    Activity Report - Detects vehicle activity periods using io332 sensor.

    The io332 attribute is a hex value. Converting to binary and reading
    the last bit tells us if the vehicle/equipment is active (1) or idle (0).

    Endpoint: GET /api/fleet/reports/activity/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "deviceName": "Truck-001",
            "activities": [
                {
                    "startTime": "2024-04-18T10:15:00",
                    "endTime": "2024-04-18T11:30:00",
                    "duration": 4500   // seconds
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

        # Validation
        if not device_id or not from_time or not to_time:
            return Response(
                {"success": False, "error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Convert device_id to integer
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

        # 2. Fetch all GPS positions for the time range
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
                "activities": [],
                "message": "No GPS data found for this vehicle in the selected range."
            })

        # 3. Sort positions by deviceTime (same as Laravel's ksort)
        positions.sort(key=lambda p: p.get("deviceTime", ""))

        # 4. Detect activity periods from io332 sensor
        activities = self._detect_activities(positions)

        return Response({
            "success": True,
            "deviceName": device_name,
            "activities": activities,
        })

    def _detect_activities(self, positions: list) -> list:
        """
        Detect activity periods from io332 sensor values.

        io332 is a hex value. Convert to binary, read last bit:
        - Last bit = 1 → activity ON (engine/equipment active)
        - Last bit = 0 → activity OFF (engine/equipment stopped)

        Laravel logic:
            $value = decbin(hexdec($position->attributes->io332));
            $movement = substr($value, -1);
        """
        activities = []
        current_activity = {}
        is_active = False
        last_position = None

        for position in positions:
            attributes = position.get("attributes", {})
            io332 = attributes.get("io332")

            # Skip positions without io332 sensor data
            if io332 is None:
                continue

            # Convert hex to binary, read last bit
            # Laravel: decbin(hexdec($io332)) then substr($value, -1)
            try:
                movement = self._get_last_bit(io332)
            except Exception:
                continue

            device_time = position.get("deviceTime", "")
            formatted_time = self._format_time(device_time)

            # Activity started (last bit = 1)
            if movement == 1 and not is_active:
                current_activity = {
                    "startTime": formatted_time,
                }
                is_active = True

            # Activity ended (last bit = 0)
            if movement == 0 and is_active:
                current_activity["endTime"] = formatted_time
                current_activity["duration"] = self._calculate_duration(
                    current_activity["startTime"],
                    current_activity["endTime"]
                )
                activities.append(current_activity.copy())
                current_activity = {}
                is_active = False

            last_position = position

        # If still active at end of range, close the last activity
        if is_active and last_position and current_activity:
            last_time = self._format_time(last_position.get("deviceTime", ""))
            current_activity["endTime"] = last_time
            current_activity["duration"] = self._calculate_duration(
                current_activity["startTime"],
                current_activity["endTime"]
            )
            activities.append(current_activity.copy())

        return activities

    def _get_last_bit(self, io332_value) -> int:
        """
        Convert io332 hex/int value to binary and get last bit.
        Laravel: decbin(hexdec($io332)) then substr($value, -1)

        io332 can come as:
        - hex string: "1A2B"
        - integer: 6699
        """
        if isinstance(io332_value, str):
            # Hex string → int → binary
            decimal = int(io332_value, 16)
        elif isinstance(io332_value, int):
            decimal = io332_value
        else:
            decimal = int(str(io332_value), 16)

        binary = bin(decimal)  # e.g. '0b1010'
        last_bit = int(binary[-1])  # last character
        return last_bit

    def _format_time(self, device_time: str) -> str:
        """
        Format deviceTime to clean string without milliseconds.
        Laravel: explode('+', Carbon->addHours(5))[0]
        We return UTC time as-is (frontend handles display).
        """
        if not device_time:
            return ""
        # Remove milliseconds and timezone
        return device_time.split('.')[0].split('+')[0]

    def _calculate_duration(self, start_time: str, end_time: str) -> int:
        """Calculate duration in seconds between two timestamps."""
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00').replace(' ', 'T'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00').replace(' ', 'T'))
            return int(abs((end_dt - start_dt).total_seconds()))
        except Exception:
            return 0
