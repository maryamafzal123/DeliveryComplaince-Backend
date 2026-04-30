import time
from datetime import datetime, timedelta
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from app.services.nominatim import NominatimService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class FleetDetailTripView(APIView):

    permission_classes = [IsFleetOrPepsi]
    EVENT_TYPES = ['alarm', 'ignitionOff', 'ignitionOn', 'geofenceExit', 'geofenceEnter']

    @extend_schema(
        parameters=[
            OpenApiParameter(name='deviceId', type=OpenApiTypes.INT, required=True),
            OpenApiParameter(name='from', type=OpenApiTypes.STR, required=True),
            OpenApiParameter(name='to', type=OpenApiTypes.STR, required=True),
        ]
    )
    def get(self, request):
        # Support multiple deviceIds
        device_ids = request.query_params.getlist('deviceId')
        if not device_ids:
            device_id = request.query_params.get('deviceId')
            device_ids = [device_id] if device_id else []

        from_time = request.query_params.get('from')
        to_time = request.query_params.get('to')

        if not device_ids or not from_time or not to_time:
            return Response(
                {'success': False, 'error': 'deviceId, from, and to are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_ids = [int(d) for d in device_ids]
        except ValueError:
            return Response(
                {'success': False, 'error': 'deviceId must be a number.'},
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
                {'success': False, 'error': 'Invalid datetime format. Use ISO 8601.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Fetch all trips for all devices
        all_trips = []
        for device_id in device_ids:
            trips_response = TraccarService.get_report_trips(
                device_id=device_id,
                from_time=from_time,
                to_time=to_time,
            )
            if trips_response['success']:
                all_trips.extend(trips_response.get('data', []))

        if not all_trips:
            return Response({
                'success': True,
                'trips': [],
                'message': 'No trips found for the selected vehicles and date range.'
            })

        # 2. Enrich each trip
        complete_trips = []
        geocode_cache = {}

        for trip in all_trips:
            # Get trip time range
            trip_from = trip.get('startTime', '').split('.')[0] + 'Z'
            trip_to = trip.get('endTime', '').split('.')[0] + 'Z'
            device_id = trip.get('deviceId')

            # Initialize enriched fields
            trip['startAddress'] = f"{trip.get('startLat', 0)}, {trip.get('startLon', 0)}"
            trip['endAddress'] = f"{trip.get('endLat', 0)}, {trip.get('endLon', 0)}"
            trip['idleStops'] = []
            trip['idleCounts'] = 0
            trip['idleTime'] = '0h 0m 0s'
            trip['route'] = []
            trip['events'] = []

            # 3. Reverse geocode start/end addresses (with cache)
            start_lat = trip.get('startLat', 0)
            start_lon = trip.get('startLon', 0)
            end_lat = trip.get('endLat', 0)
            end_lon = trip.get('endLon', 0)

            start_key = (round(start_lat, 4), round(start_lon, 4))
            end_key = (round(end_lat, 4), round(end_lon, 4))

            if start_key not in geocode_cache:
                geocode_cache[start_key] = NominatimService.reverse_geocode(start_lat, start_lon)
                time.sleep(0.3)
            trip['startAddress'] = geocode_cache[start_key]

            if end_key not in geocode_cache:
                geocode_cache[end_key] = NominatimService.reverse_geocode(end_lat, end_lon)
                time.sleep(0.3)
            trip['endAddress'] = geocode_cache[end_key]

            # 4. Fetch GPS positions for this trip
            positions_response = TraccarService.get_positions(device_id=device_id)
            # Use route endpoint with trip time range for accurate positions
            route_response = TraccarService.get_report_route(
                device_id=device_id,
                from_time=trip_from,
                to_time=trip_to,
            )

            positions_map = {}
            if route_response['success']:
                positions = route_response.get('data', [])

                # Build route lat/lng array
                # Laravel: routesLatLng() — filters valid coordinates
                trip['route'] = [
                    {'latitude': p['latitude'], 'longitude': p['longitude']}
                    for p in positions
                    if p.get('latitude') and p.get('longitude')
                    and p['latitude'] > 0 and p['longitude'] > 0
                ]

                # Build positions map by ID for event matching
                positions_map = {p['id']: p for p in positions}

            # 5. Fetch events for this trip
            if positions_map:
                events_response = TraccarService.get_report_events(
                    device_id=device_id,
                    from_time=trip_from,
                    to_time=trip_to,
                    event_types=self.EVENT_TYPES,
                )

                if events_response['success']:
                    raw_events = events_response.get('data', [])

                    # 6. Match events to positions
                    # Laravel: position_fetch()
                    idle_events, all_events = self._position_fetch(
                        raw_events, positions_map, trip_from, trip_to
                    )

                    trip['events'] = all_events

                    # 7. Calculate idle time within this trip
                    if idle_events:
                        idle_stops, idle_count, idle_duration = self._idle_time_calculator(
                            idle_events, trip_from, trip_to
                        )
                        trip['idleStops'] = idle_stops
                        trip['idleCounts'] = idle_count
                        trip['idleTime'] = self._format_duration(idle_duration)

            complete_trips.append(trip)

        return Response({
            'success': True,
            'totalTrips': len(complete_trips),
            'trips': complete_trips,
        })

    def _position_fetch(
        self,
        events: list,
        positions_map: dict,
        from_time: str,
        to_time: str
    ) -> tuple:
        """
        Match events to positions and separate into idle and other events.
        Laravel: position_fetch() method

        Returns:
            (idle_events, all_events)
        """
        idle_events = []
        other_events = []

        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
        except Exception:
            return [], []

        for event in events:
            pos_id = event.get('positionId')

            # Only process events that have positions and are within trip time range
            if not pos_id or pos_id not in positions_map:
                continue

            server_time = event.get('serverTime', '')
            try:
                event_dt = datetime.fromisoformat(
                    server_time.split('.')[0].replace('Z', '+00:00')
                )
                if not (from_dt < event_dt < to_dt):
                    continue
            except Exception:
                continue

            position = positions_map[pos_id]
            pos_attrs = position.get('attributes', {})

            # Enrich event with position data
            enriched = dict(event)
            enriched['serverTime'] = position.get('deviceTime', server_time).split('.')[0]
            enriched['lat'] = position.get('latitude', 0)
            enriched['lng'] = position.get('longitude', 0)

            event_type = event.get('type', '')
            alarm_type = event.get('attributes', {}).get('alarm', '')

            if event_type == 'alarm':
                # Check for idle alarm via event code 251 or io251
                event_code = pos_attrs.get('event')
                if event_code == 251 or alarm_type == 'idle':
                    io251 = pos_attrs.get('io251')
                    if io251 == 1:
                        enriched['type'] = 'idleOn'
                    else:
                        enriched['type'] = 'idleOff'
                    idle_events.append(enriched)
                else:
                    # Other alarm type — use first part of alarm string
                    enriched['type'] = alarm_type.split(',')[0] if alarm_type else 'alarm'
                    other_events.append(enriched)

            elif event_type in ['ignitionOn', 'ignitionOff']:
                # Ignition events go to both lists
                other_events.append(enriched)
                idle_events.append(enriched)

            else:
                # geofenceEnter, geofenceExit, etc.
                other_events.append(enriched)

        return idle_events, other_events

    def _idle_time_calculator(
        self,
        events: list,
        from_time: str,
        to_time: str
    ) -> tuple:
        """
        Calculate idle stops and total idle duration within a trip.
        Laravel: idleTimeCalculator() method

        Returns:
            (idle_stops, idle_count, total_duration_seconds)
        """
        stoppage_array = []
        flag = True
        total_duration = 0
        current_stop = {}
        last_event = None

        for i, event in enumerate(events):
            event_type = event.get('type', '')
            server_time = event.get('serverTime', '')
            lat = event.get('lat', 0)
            lng = event.get('lng', 0)
            last_event = event

            # IDLE STARTED
            if event_type == 'idleOn' and flag:
                flag = False
                start_time = server_time.split('.')[0] + 'Z'
                # Subtract 5 minutes (Laravel logic)
                try:
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    start_dt = start_dt - timedelta(minutes=5)
                    start_time = start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
                except Exception:
                    pass
                current_stop = {
                    'startTime': start_time,
                    'latitude': lat,
                    'longitude': lng,
                }

            # IDLE ENDED or IGNITION OFF
            if event_type in ['idleOff', 'ignitionOff']:
                # Handle case where first event is idleOff
                if i == 0 and event_type == 'idleOff':
                    flag = False
                    try:
                        start_dt = datetime.fromisoformat(
                            from_time.replace('Z', '+00:00')
                        ) - timedelta(minutes=5)
                        start_time = start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
                    except Exception:
                        start_time = from_time
                    current_stop = {
                        'startTime': start_time,
                        'latitude': lat,
                        'longitude': lng,
                    }

                if not flag and current_stop:
                    end_time = server_time.split('.')[0] + 'Z'
                    current_stop['endTime'] = end_time

                    duration = self._calculate_duration(
                        current_stop['startTime'], end_time
                    )
                    current_stop['duration'] = duration
                    total_duration += duration

                    stoppage_array.append(dict(current_stop))
                    current_stop = {}
                    flag = True

        # Handle still-active idle at end of trip
        if last_event and last_event.get('type') == 'idleOn' and not flag:
            current_stop['endTime'] = to_time
            duration = self._calculate_duration(current_stop['startTime'], to_time)
            current_stop['duration'] = duration
            total_duration += duration
            stoppage_array.append(dict(current_stop))

        return stoppage_array, len(stoppage_array), total_duration

    def _format_duration(self, seconds: int) -> str:
        """Format seconds into Xh Xm Xs string."""
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours}h {mins}m {secs}s"

    def _calculate_duration(self, start_time: str, end_time: str) -> int:
        """Calculate duration in seconds between two ISO timestamps."""
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            return int(abs((end_dt - start_dt).total_seconds()))
        except Exception:
            return 0
