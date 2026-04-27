"""
Fleet Driver Safety Report
Analyzes driving behavior by processing alarm events and GPS positions.

Logic:
1. Fetch total distance (from trips)
2. Fetch all alarm events in time range
3. Get positions for each alarm event (in chunks of 300)
4. Categorize alarms: hardAcceleration, hardBraking, hardCornering, idle
5. Count overspeed violations from route positions
6. Calculate safety score (0-100) based on events per km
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


class FleetDriverSafetyView(APIView):
    """
    Driver Safety Report - Analyzes driving behavior for a vehicle.

    Endpoint: GET /api/fleet/reports/driver-safety/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "deviceName": "Truck-001",
            "totalKm": 125.5,
            "speedLimit": 70,
            "safetyScore": 85,        // 0-100 (100 = perfect)
            "scoreGrade": "B",        // A/B/C/D/F
            "counter": {
                "hardAcceleration": 3,
                "hardBraking": 5,
                "hardCornering": 2,
                "idleOn": 4,
                "deviceOverspeed": 6
            },
            "events": [
                {
                    "id": 123,
                    "deviceId": 1057,
                    "positionId": 456,
                    "serverTime": "2024-04-18T10:15:00",
                    "latitude": 31.5204,
                    "longitude": 74.3587,
                    "type": "hardBraking"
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

        # 1. Get device details (name + speed limit)
        device_response = TraccarService.get_devices(device_id=device_id)
        devices = device_response.get("data", []) if device_response["success"] else []
        device = devices[0] if devices else {}

        if not device:
            return Response(
                {"success": False, "error": "Device not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        device_name = device.get("name", "Unknown")
        speed_limit = self._get_speed_limit(device)

        # 2. Get total distance from trips
        total_km = self._get_total_km(device_id, from_time, to_time)

        # 3. Fetch all alarm events
        events_response = TraccarService.get_report_events(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
            event_types=["alarm"]
        )

        final_events = []
        counter = {
            "hardAcceleration": 0,
            "hardBraking": 0,
            "hardCornering": 0,
            "idleOn": 0,
            "deviceOverspeed": 0,
        }

        if events_response["success"] and total_km > 0:
            events = events_response.get("data", [])

            # 4. Build events dict keyed by positionId
            events_by_position = {}
            for event in events:
                pos_id = event.get("positionId")
                if pos_id:
                    events_by_position[pos_id] = event

            # 5. Fetch positions in chunks of 300 (Laravel logic)
            position_ids = list(events_by_position.keys())
            all_positions = self._fetch_positions_in_chunks(position_ids, chunk_size=300)

            # 6. Categorize each event from its position data
            for position in all_positions:
                pos_id = position.get("id")
                if pos_id not in events_by_position:
                    continue

                event = events_by_position[pos_id]
                attributes = event.get("attributes", {})
                pos_attributes = position.get("attributes", {})

                # Format time
                device_time = position.get("deviceTime", "")
                server_time = device_time.split('.')[0].split('+')[0]

                event_data = {
                    "id": event.get("id"),
                    "deviceId": event.get("deviceId"),
                    "positionId": pos_id,
                    "serverTime": server_time,
                    "latitude": position.get("latitude"),
                    "longitude": position.get("longitude"),
                }

                # Categorize alarm type
                # Laravel: checks alarm attribute and io251 for idle
                alarm_type = attributes.get("alarm", "")

                if alarm_type == "idle":
                    # io251 = 1 means idle started, 0 means idle ended
                    io251 = pos_attributes.get("io251")
                    if io251 == 1:
                        event_data["type"] = "idleOn"
                    else:
                        event_data["type"] = "idleOff"
                else:
                    event_data["type"] = alarm_type

                final_events.append(event_data)

        # 7. Count events per type
        for event in final_events:
            event_type = event.get("type", "")
            if event_type in counter:
                counter[event_type] += 1

        # Laravel: if idleOn < idleOff, set idleOn = idleOff
        if counter["idleOn"] < counter.get("idleOff", 0):
            counter["idleOn"] = counter.get("idleOff", 0)

        # 8. Count overspeed violations from route positions
        counter["deviceOverspeed"] = self._count_overspeed(
            device_id, from_time, to_time, speed_limit
        )

        # 9. Calculate safety score
        safety_score, grade = self._calculate_safety_score(counter, total_km)

        return Response({
            "success": True,
            "deviceName": device_name,
            "totalKm": round(total_km, 2),
            "speedLimit": speed_limit,
            "safetyScore": safety_score,
            "scoreGrade": grade,
            "counter": counter,
            "events": final_events,
        })

    def _get_speed_limit(self, device: dict) -> int:
        """Get speed limit from device attribute or default 70 km/h."""
        attributes = device.get("attributes", {})
        if "speedLimit" in attributes:
            try:
                knots = float(attributes["speedLimit"])
                return int(math.ceil((knots * 1.852) - 0.5))
            except (ValueError, TypeError):
                pass
        return 70

    def _get_total_km(self, device_id: int, from_time: str, to_time: str) -> float:
        """
        Get total distance driven from trips.
        Laravel: sums trip distances, filters out unrealistic values (>3000km).
        Falls back to summary report if no trips.
        """
        trips_response = TraccarService.get_report_trips(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )

        if trips_response["success"]:
            trips = trips_response.get("data", [])
            if trips:
                total = 0
                for trip in trips:
                    km = trip.get("distance", 0) / 1000
                    # Filter out GPS glitches (unrealistic distances)
                    if -3000 < km < 3000:
                        total += km
                return round(total, 2)

        # Fallback to summary report
        summary_response = TraccarService.get_report_summary(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )
        if summary_response["success"]:
            summaries = summary_response.get("data", [])
            if summaries:
                return summaries[0].get("distance", 0) / 1000

        return 0

    def _fetch_positions_in_chunks(self, position_ids: list, chunk_size: int = 300) -> list:
        """
        Fetch positions in chunks to avoid URL length limits.
        Laravel: array_chunk($events_sorted, 300)
        """
        all_positions = []

        for i in range(0, len(position_ids), chunk_size):
            chunk = position_ids[i:i + chunk_size]
            response = TraccarService.get_positions_by_ids(chunk)
            if response["success"]:
                all_positions.extend(response.get("data", []))

        return all_positions

    def _count_overspeed(
        self,
        device_id: int,
        from_time: str,
        to_time: str,
        speed_limit: int
    ) -> int:
        """
        Count number of overspeed violations from route positions.
        Laravel: makeReport() — counts transitions from over to under speed limit.
        Each transition = 1 violation event.
        """
        route_response = TraccarService.get_report_route(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )

        if not route_response["success"]:
            return 0

        positions = route_response.get("data", [])
        count = 0
        is_overspeeding = False

        for position in positions:
            speed_knots = position.get("speed", 0) or 0
            speed_kmh = abs(math.ceil((speed_knots * 1.852) - 0.5))

            if speed_kmh > speed_limit and not is_overspeeding:
                is_overspeeding = True

            if speed_kmh <= speed_limit and is_overspeeding:
                count += 1
                is_overspeeding = False

        return count

    def _calculate_safety_score(self, counter: dict, total_km: float) -> tuple:
        """
        Calculate safety score (0-100) based on events per km.

        Scoring logic:
        - Start with 100 points
        - Deduct points based on events per 100km
        - Each event type has different weight

        Weights (deduction per event per 100km):
        - hardBraking:      -3 points
        - hardAcceleration: -2 points
        - hardCornering:    -2 points
        - deviceOverspeed:  -4 points
        - idleOn:           -1 point

        Grade:
        A = 90-100
        B = 75-89
        C = 60-74
        D = 45-59
        F = 0-44
        """
        if total_km <= 0:
            return 0, "N/A"

        score = 100.0
        per_100km = 100 / total_km  # multiplier to normalize per 100km

        score -= counter.get("hardBraking", 0) * 3 * per_100km
        score -= counter.get("hardAcceleration", 0) * 2 * per_100km
        score -= counter.get("hardCornering", 0) * 2 * per_100km
        score -= counter.get("deviceOverspeed", 0) * 4 * per_100km
        score -= counter.get("idleOn", 0) * 1 * per_100km

        score = max(0, min(100, round(score)))

        if score >= 90:
            grade = "A"
        elif score >= 75:
            grade = "B"
        elif score >= 60:
            grade = "C"
        elif score >= 45:
            grade = "D"
        else:
            grade = "F"

        return score, grade
