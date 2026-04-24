from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from app.services.nominatim import NominatimService
from datetime import datetime, timedelta
from typing import List, Dict, Any
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

class FleetTripReportView(APIView):
    """
    Trip Report - Shows all trips for selected vehicles in date range.
    Includes reverse geocoded start/end addresses.
    
    Query Params:
        - deviceId: Single ID or multiple (deviceId=1&deviceId=2)
        - from: ISO timestamp (2024-01-10T00:00:00.000Z)
        - to: ISO timestamp
    
    Endpoint: GET /api/v1/fleet/reports/trips/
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
        # Support multiple devices
        device_ids = request.query_params.getlist("deviceId")
        if not device_ids:
            device_id = request.query_params.get("deviceId")
            device_ids = [device_id] if device_id else []
        
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        # Validation
        if not device_ids or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Date validation & swap if reversed (Laravel logic)
        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
            
            if from_dt > to_dt:
                from_time, to_time = to_time, from_time
        except ValueError:
            return Response(
                {"error": "Invalid datetime format. Use ISO 8601."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        all_trips = []
        
        # Fetch trips for all selected devices
        for device_id in device_ids:
            try:
                response = TraccarService.get_report_trips(
                    device_id=int(device_id),
                    from_time=from_time,
                    to_time=to_time,
                )

                if response["success"]:
                    trips = response.get("data", [])
                    
                    # Add reverse geocoding to each trip
                    for trip in trips:
                        trip["startAddress"] = NominatimService.reverse_geocode(
                            trip.get("startLat"), 
                            trip.get("startLon")
                        )
                        trip["endAddress"] = NominatimService.reverse_geocode(
                            trip.get("endLat"), 
                            trip.get("endLon")
                        )
                        
                        # Clean timestamps (remove milliseconds)
                        if "startTime" in trip:
                            trip["startTime"] = trip["startTime"].split('.')[0] + 'Z'
                        if "endTime" in trip:
                            trip["endTime"] = trip["endTime"].split('.')[0] + 'Z'
                    
                    all_trips.extend(trips)
            except ValueError:
                # Invalid device_id (not a number)
                continue

        return Response({
            "success": True,
            "trips": all_trips,
        })


class FleetStopReportView(APIView):
    """
    Stop Report - Shows all stops for selected vehicles in date range.
    Includes reverse geocoded addresses and duration.
    
    Query Params:
        - deviceId: Single ID or multiple
        - from: ISO timestamp
        - to: ISO timestamp
    
    Endpoint: GET /api/v1/fleet/reports/stops/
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
        # Multi-device support
        device_ids = request.query_params.getlist("deviceId")
        if not device_ids:
            device_id = request.query_params.get("deviceId")
            device_ids = [device_id] if device_id else []
        
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_ids or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Date validation
        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
            if from_dt > to_dt:
                from_time, to_time = to_time, from_time
        except ValueError:
            return Response(
                {"error": "Invalid datetime format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        all_stops = []
        
        for device_id in device_ids:
            try:
                response = TraccarService.get_report_stops(
                    device_id=int(device_id),
                    from_time=from_time,
                    to_time=to_time,
                )

                if response["success"]:
                    stops = response.get("data", [])
                    
                    # Add address to each stop
                    for stop in stops:
                        stop["address"] = NominatimService.reverse_geocode(
                            stop.get("latitude"),
                            stop.get("longitude")
                        )
                        
                        # Clean timestamps
                        if "startTime" in stop:
                            stop["startTime"] = stop["startTime"].split('+')[0]
                        if "endTime" in stop:
                            stop["endTime"] = stop["endTime"].split('+')[0]
                    
                    all_stops.extend(stops)
            except ValueError:
                continue

        return Response({
            "success": True,
            "stops": all_stops,
        })


class FleetSummaryReportView(APIView):
    """
    Summary Report - Distance, speed, engine hours for vehicles.
    
    Query Params:
        - deviceId: Single ID or multiple
        - from: ISO timestamp
        - to: ISO timestamp
    
    Endpoint: GET /api/v1/fleet/reports/summary/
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
        # Multi-device support
        device_ids = request.query_params.getlist("deviceId")
        if not device_ids:
            device_id = request.query_params.get("deviceId")
            device_ids = [device_id] if device_id else []
        
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_ids or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Date validation
        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
            if from_dt > to_dt:
                from_time, to_time = to_time, from_time
        except ValueError:
            return Response(
                {"error": "Invalid datetime format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        all_summaries = []
        
        for device_id in device_ids:
            try:
                response = TraccarService.get_report_summary(
                    device_id=int(device_id),
                    from_time=from_time,
                    to_time=to_time,
                )

                if response["success"]:
                    summaries = response.get("data", [])
                    all_summaries.extend(summaries)
            except ValueError:
                continue

        return Response({
            "success": True,
            "summary": all_summaries,
        })


class FleetRouteView(APIView):
    """
    Route View - Shows GPS route + calculated stoppages + accidents/alarms.
    Most complex view - implements Laravel's FleetTripRouteController logic.
    
    Query Params:
        - deviceId: Single device ID (required)
        - from: ISO timestamp
        - to: ISO timestamp
    
    Returns:
        - route: All GPS positions in time range
        - stoppages: Calculated stops (>= 3 min, based on ignition/idle events)
        - accidents: Power cut and accident events
    
    Endpoint: GET /api/v1/fleet/reports/route/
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
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
        except ValueError:
            return Response(
                {"error": "deviceId must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Get route data (all GPS positions)
        route_response = TraccarService.get_report_route(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )

        if not route_response["success"]:
            return Response(
                {"error": "Failed to fetch route."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        route = route_response.get("data", [])

        # 2. Get events for stoppage calculation (ignitionOn/Off, idle alarms)
        event_types = ["ignitionOn", "ignitionOff", "alarm"]
        events_response = TraccarService.get_report_events(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
            event_types=event_types
        )

        events = []
        if events_response["success"]:
            events = events_response.get("data", [])

        # 3. Filter only relevant events (ignition + idle alarms)
        filtered_events = self._filter_events(events)

        # 4. Fetch positions for events (batch request)
        events_with_positions = self._fetch_positions_for_events(filtered_events)

        # 5. Calculate stoppages from events
        stoppages = self._calculate_stoppages(
            events_with_positions, 
            from_time, 
            to_time
        )

        # 6. Get accident/power cut events separately
        alarm_events_response = TraccarService.get_report_events(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
            event_types=["alarm"]
        )

        accident_events = []
        if alarm_events_response["success"]:
            all_alarms = alarm_events_response.get("data", [])
            for alarm in all_alarms:
                alarm_type = alarm.get("attributes", {}).get("alarm")
                if alarm_type in ["powerCut", "accident"]:
                    accident_events.append(alarm)

        # Fetch positions for accident events
        accident_positions = self._fetch_positions_for_events(accident_events)

        return Response({
            "success": True,
            "route": route,
            "stoppages": stoppages,
            "accidents": accident_positions,
        })

    def _filter_events(self, events: List[Dict]) -> List[Dict]:
        """
        Filter events to only include:
        - ignitionOn
        - ignitionOff
        - alarm with type 'idle'
        """
        filtered = []
        for event in events:
            event_type = event.get("type")
            
            if event_type in ["ignitionOn", "ignitionOff"]:
                filtered.append(event)
            elif event_type == "alarm":
                alarm_type = event.get("attributes", {}).get("alarm")
                if alarm_type == "idle":
                    filtered.append(event)
        
        return filtered

    def _fetch_positions_for_events(self, events: List[Dict]) -> List[Dict]:
        """
        Fetch position data for events in batches.
        Laravel's positionsFetcher() logic.
        
        Splits events into 2 batches to avoid large single request.
        """
        if not events:
            return []

        # Sort events by positionId to maintain order
        events_dict = {event.get("positionId"): event for event in events if event.get("positionId")}
        position_ids = sorted(events_dict.keys())

        if not position_ids:
            return []

        # Split into 2 batches (Laravel logic)
        mid_point = len(position_ids) // 2
        batch1 = position_ids[:mid_point]
        batch2 = position_ids[mid_point:]

        positions_map = {}

        # Fetch batch 1
        if batch1:
            pos_response = TraccarService.get_positions_by_ids(batch1)
            if pos_response["success"]:
                for pos in pos_response.get("data", []):
                    positions_map[pos["id"]] = pos

        # Fetch batch 2
        if batch2:
            pos_response = TraccarService.get_positions_by_ids(batch2)
            if pos_response["success"]:
                for pos in pos_response.get("data", []):
                    positions_map[pos["id"]] = pos

        # Merge position data into events
        enriched_events = []
        for pos_id in position_ids:
            event = events_dict[pos_id]
            
            if pos_id in positions_map:
                position = positions_map[pos_id]
                event["lat"] = position.get("latitude")
                event["lng"] = position.get("longitude")
                event["deviceTime"] = position.get("deviceTime")
                
                # Check for idle status (io251)
                io251 = position.get("attributes", {}).get("io251")
                if io251 is not None:
                    event["idle"] = io251
            
            enriched_events.append(event)

        return enriched_events

    def _calculate_stoppages(
        self, 
        events: List[Dict], 
        from_time: str, 
        to_time: str
    ) -> List[Dict]:
        """
        Calculate stoppages from ignition and idle events.
        Laravel's stoppageCalculator() implementation.
        
        Rules:
        - Minimum stoppage duration: 180 seconds (3 minutes)
        - Stop starts at: ignitionOff OR idle alarm start
        - Stop ends at: ignitionOn OR idle alarm end
        - For idle alarms, subtract 3 minutes from start time
        """
        MIN_DURATION = 180  # seconds
        stoppages = []
        
        current_stop = {}
        is_stopped = False
        
        for i, event in enumerate(events):
            event_type = event.get("type")
            server_time = event.get("serverTime", "").split('.')[0] + 'Z'
            
            # IGNITION ON - Vehicle started moving
            if event_type == "ignitionOn":
                if current_stop:
                    current_stop["endTime"] = server_time
                    
                    # If this is first event, set start from from_time
                    if i == 0:
                        current_stop["startTime"] = from_time
                        current_stop["latitude"] = event.get("lat")
                        current_stop["longitude"] = event.get("lng")
                    
                    # Calculate duration
                    duration = self._calculate_duration(
                        current_stop.get("startTime"),
                        current_stop["endTime"]
                    )
                    
                    if duration is not None:
                        current_stop["duration"] = duration
                        
                        # Only add if >= 3 minutes
                        if duration >= MIN_DURATION:
                            stoppages.append(current_stop.copy())
                    
                    current_stop = {}
                is_stopped = False
            
            # IGNITION OFF - Vehicle stopped
            elif event_type == "ignitionOff":
                is_stopped = True
                current_stop = {
                    "startTime": server_time,
                    "latitude": event.get("lat"),
                    "longitude": event.get("lng"),
                }
            
            # IDLE ALARM
            elif event_type == "alarm":
                alarm_type = event.get("attributes", {}).get("alarm")
                idle_status = event.get("idle")
                
                if alarm_type == "idle":
                    # Idle started (idle = 1)
                    if idle_status == 1 and not is_stopped:
                        is_stopped = True
                        
                        # Subtract 3 minutes from event time
                        try:
                            event_dt = datetime.fromisoformat(server_time.replace('Z', '+00:00'))
                            start_dt = event_dt - timedelta(minutes=3)
                            start_time_str = start_dt.isoformat().replace('+00:00', 'Z')
                        except:
                            start_time_str = server_time
                        
                        current_stop = {
                            "startTime": start_time_str,
                            "latitude": event.get("lat"),
                            "longitude": event.get("lng"),
                        }
                    
                    # Idle ended (idle = 0)
                    elif idle_status == 0:
                        if current_stop:
                            current_stop["endTime"] = server_time
                            
                            # If first event, adjust
                            if i == 0:
                                try:
                                    event_dt = datetime.fromisoformat(server_time.replace('Z', '+00:00'))
                                    start_dt = event_dt - timedelta(minutes=3)
                                    current_stop["startTime"] = start_dt.isoformat().replace('+00:00', 'Z')
                                except:
                                    current_stop["startTime"] = from_time
                                
                                current_stop["latitude"] = event.get("lat")
                                current_stop["longitude"] = event.get("lng")
                            
                            duration = self._calculate_duration(
                                current_stop.get("startTime"),
                                current_stop["endTime"]
                            )
                            
                            if duration is not None:
                                current_stop["duration"] = duration
                                
                                if duration >= MIN_DURATION:
                                    stoppages.append(current_stop.copy())
                            
                            current_stop = {}
                        is_stopped = False

        return stoppages

    def _calculate_duration(self, start_time: str, end_time: str) -> int:
        """Calculate duration in seconds between two ISO timestamps."""
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            duration = (end_dt - start_dt).total_seconds()
            return int(duration)
        except:
            return None
