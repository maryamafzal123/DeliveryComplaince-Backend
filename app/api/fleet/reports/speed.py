"""
Fleet Speed Report
Returns all speed data points for a vehicle in a time range.
Used for drawing speed charts/graphs on the frontend.

Logic:
1. Fetch all GPS positions (route) for time range
2. Extract speed, time, lat/lng from each position
3. Convert speed from knots to km/h
4. Determine speed limit (device attribute or default 70)
5. Mark each point as violation or normal
6. Return all data points + summary stats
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


class FleetSpeedReportView(APIView):
    """
    Speed Report - Returns all speed data points for a vehicle.
    Used to draw speed chart over time.

    Endpoint: GET /api/fleet/reports/speed/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "deviceName": "Truck-001",
            "speedLimit": 70,
            "summary": {
                "maxSpeed": 95,
                "avgSpeed": 45,
                "totalPoints": 2863,
                "violationPoints": 120,   // points above speed limit
                "violationPercent": 4.2
            },
            "speedData": [
                {
                    "deviceTime": "2024-04-18T10:15:00",
                    "speed": 45,              // km/h
                    "latitude": 31.5204,
                    "longitude": 74.3587,
                    "isViolation": false      // true if above speed limit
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

        # 1. Get device details (name + speed limit attribute)
        device_response = TraccarService.get_devices(device_id=device_id)
        if not device_response["success"]:
            return Response(
                {"success": False, "error": "Failed to fetch device."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        devices = device_response.get("data", [])
        device = devices[0] if devices else {}

        if not device:
            return Response(
                {"success": False, "error": "Device not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        device_name = device.get("name", "Unknown")

        # 2. Determine speed limit
        # Laravel: ceil(($device->attributes->speedLimit * 1.852) - 0.5)
        speed_limit = self._get_speed_limit(device)

        # 3. Fetch all GPS positions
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
                "speedLimit": speed_limit,
                "summary": {
                    "maxSpeed": 0,
                    "avgSpeed": 0,
                    "totalPoints": 0,
                    "violationPoints": 0,
                    "violationPercent": 0,
                },
                "speedData": [],
                "message": "No GPS data found for this vehicle in the selected range."
            })

        # 4. Process positions — extract speed data points
        speed_data = self._process_positions(positions, speed_limit)

        # 5. Calculate summary stats
        summary = self._calculate_summary(speed_data, speed_limit)

        return Response({
            "success": True,
            "deviceName": device_name,
            "speedLimit": speed_limit,
            "summary": summary,
            "speedData": speed_data,
        })

    def _get_speed_limit(self, device: dict) -> int:
        """
        Get speed limit for device.
        Priority: device attribute → default 70 km/h
        Laravel: ceil(($device->attributes->speedLimit * 1.852) - 0.5)
        """
        attributes = device.get("attributes", {})
        if "speedLimit" in attributes:
            try:
                knots = float(attributes["speedLimit"])
                return int(math.ceil((knots * 1.852) - 0.5))
            except (ValueError, TypeError):
                pass
        return 70

    def _process_positions(self, positions: list, speed_limit: int) -> list:
        """
        Extract speed data points from GPS positions.
        Converts speed from knots to km/h.
        Laravel: abs(ceil(($route->speed * 1.852) - 0.5))
        Marks each point as violation if above speed limit.
        """
        speed_data = []

        for pos in positions:
            # Skip if no speed attribute
            speed_knots = pos.get("speed")
            if speed_knots is None:
                continue

            # Convert knots → km/h
            # Laravel: abs(ceil(($route->speed * 1.852) - 0.5))
            speed_kmh = abs(math.ceil((speed_knots * 1.852) - 0.5))

            # Get device time
            device_time = pos.get("deviceTime") or pos.get("serverTime", "")
            # Clean timestamp — remove milliseconds
            device_time = device_time.split('.')[0].split('+')[0]

            speed_data.append({
                "deviceTime": device_time,
                "speed": speed_kmh,
                "latitude": pos.get("latitude", 0),
                "longitude": pos.get("longitude", 0),
                "isViolation": speed_kmh > speed_limit,
            })

        return speed_data

    def _calculate_summary(self, speed_data: list, speed_limit: int) -> dict:
        """
        Calculate summary statistics from speed data points.
        """
        if not speed_data:
            return {
                "maxSpeed": 0,
                "avgSpeed": 0,
                "totalPoints": 0,
                "violationPoints": 0,
                "violationPercent": 0,
            }

        speeds = [p["speed"] for p in speed_data]
        violation_points = sum(1 for s in speeds if s > speed_limit)
        total_points = len(speeds)

        return {
            "maxSpeed": max(speeds),
            "avgSpeed": round(sum(speeds) / total_points),
            "totalPoints": total_points,
            "violationPoints": violation_points,
            "violationPercent": round((violation_points / total_points) * 100, 2),
        }
