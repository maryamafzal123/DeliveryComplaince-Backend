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


class FleetIdleReportView(APIView):
    """
    Idle Report - Detects idle periods for vehicles.

    Detects when vehicle engine is running but not moving (idling).
    Tracks fuel wasted and location for each idle period.
    Minimum idle duration: 3 minutes (180 seconds).

    Endpoint: GET /api/fleet/reports/idle/

    Query Params:
        - deviceId: Single or multiple (deviceId=1&deviceId=2)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "stops": [
                {
                    "deviceId": 1057,
                    "startTime": "2024-04-18T10:15:00Z",
                    "endTime": "2024-04-18T10:45:00Z",
                    "duration": 1800,         // seconds
                    "latitude": 31.5204,
                    "longitude": 74.3587,
                    "address": "Lahore, Punjab",
                    "spentFuel": 0.5,         // liters or N/A
                    "startFuel": 45000,       // raw io12 value
                    "endFuel": 44500,         // raw io12 value
                }
            ]
        }
    """
    permission_classes = [IsFleetOrPepsi]
    MIN_DURATION = 180  # 3 minutes in seconds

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

        # Validate and convert device IDs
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

        # 1. Fetch events for all devices
        # Laravel: ignitionOn, ignitionOff, alarm types
        all_events = []
        for device_id in device_ids:
            events_response = TraccarService.get_report_events(
                device_id=device_id,
                from_time=from_time,
                to_time=to_time,
                event_types=['ignitionOn', 'ignitionOff', 'alarm']
            )
            if events_response['success']:
                all_events.extend(events_response.get('data', []))

        
        if not all_events:
            return Response({
                'success': True,
                'stops': [],
                'message': 'No events found for the selected vehicles and date range.'
            })

        # 2. Get positions for all events in chunks of 300
        # Laravel: array_chunk($events, 300)
        position_ids = [e.get('positionId') for e in all_events if e.get('positionId')]
        all_positions = self._fetch_positions_in_chunks(position_ids, chunk_size=300)

        # Build positions map by ID
        positions_map = {p['id']: p for p in all_positions}

        # 3. Enrich events with position data
        # Laravel: position_fetch() method
        enriched_events = self._enrich_events(all_events, positions_map)

        # 4. Calculate idle periods per device
        # Laravel: idleCalculator() method
        all_stops = self._idle_calculator(device_ids, enriched_events, from_time, to_time)

        # 5. Filter stops >= 3 minutes
        # Laravel: if ($stop['duration'] > 180)
        filtered_stops = [s for s in all_stops if s.get('duration', 0) >= self.MIN_DURATION]

        # 6. Reverse geocode — cache repeated coordinates
        geocode_cache = {}
        for stop in filtered_stops:
            lat = stop.get('latitude', 0)
            lng = stop.get('longitude', 0)
            if lat and lng:
                key = (round(lat, 4), round(lng, 4))
                if key not in geocode_cache:
                    geocode_cache[key] = NominatimService.reverse_geocode(lat, lng) or f'{lat}, {lng}'
                    time.sleep(0.3)
                stop['address'] = geocode_cache[key]
            else:
                stop['address'] = 'Unknown location'

        return Response({
            'success': True,
            'totalStops': len(filtered_stops),
            'stops': filtered_stops,
        })

    def _fetch_positions_in_chunks(self, position_ids: list, chunk_size: int = 300) -> list:
        """
        Fetch positions in chunks to avoid URL length limits.
        Laravel: array_chunk($events, 300)
        """
        all_positions = []
        for i in range(0, len(position_ids), chunk_size):
            chunk = position_ids[i:i + chunk_size]
            response = TraccarService.get_positions_by_ids(chunk)
            if response['success']:
                all_positions.extend(response.get('data', []))
        return all_positions

    def _enrich_events(self, events: list, positions_map: dict) -> list:
        """
        Enrich events with position data.
        Laravel: position_fetch() method

        - Replaces serverTime with deviceTime from position
        - Adds lat, lng from position
        - Adds fuel level from io12 attribute
        - Detects idleOn/idleOff from io251 attribute
        """
        enriched = []

        for event in events:
            pos_id = event.get('positionId')
            if not pos_id or pos_id not in positions_map:
                continue

            position = positions_map[pos_id]
            pos_attrs = position.get('attributes', {})

            # Copy event and enrich with position data
            enriched_event = dict(event)

            # Replace serverTime with deviceTime (more accurate)
            enriched_event['serverTime'] = position.get('deviceTime', event.get('serverTime', ''))

            # Add coordinates
            enriched_event['lat'] = position.get('latitude', 0)
            enriched_event['lng'] = position.get('longitude', 0)

            # Add fuel level from io12 sensor
            # Laravel: $positions[$event->positionId]->attributes->io12
            enriched_event['fuel'] = pos_attrs.get('io12', 0) or 0

            # Detect idle type from io251 and event attribute
            # Laravel: if ($positions[$event->positionId]->attributes->event == 251)
            event_code = pos_attrs.get('event')
            event_type = event.get('type', '')
            alarm_type = event.get('attributes', {}).get('alarm', '')

            if event_code == 251 or alarm_type == 'idle':
                io251 = pos_attrs.get('io251')
                if io251 == 1:
                    enriched_event['type'] = 'idleOn'
                else:
                    enriched_event['type'] = 'idleOff'

            enriched.append(enriched_event)

        return enriched

    def _idle_calculator(
        self,
        device_ids: list,
        events: list,
        from_time: str,
        to_time: str
    ) -> list:
        """
        Calculate idle periods from events.
        Laravel: idleCalculator() method

        Rules:
        - idleOn → start idle period (subtract 5 minutes from start)
        - idleOff OR ignitionOff → end idle period
        - Calculate duration and fuel consumed
        - Minimum duration: 180 seconds (filtered later)
        """
        # Group events by device
        # Laravel: $seperate_events[$d] = Null; foreach events
        events_by_device = {d: [] for d in device_ids}
        for event in events:
            device_id = event.get('deviceId')
            if device_id in events_by_device:
                events_by_device[device_id].append(event)

        all_stops = []

        for device_id, device_events in events_by_device.items():
            if not device_events:
                continue

            flag = True  # True = not currently idling
            current_stop = {}
            i = 0

            for event in device_events:
                i += 1
                event_type = event.get('type', '')
                server_time = event.get('serverTime', '')
                fuel = event.get('fuel', 0)
                lat = event.get('lat', 0)
                lng = event.get('lng', 0)

                # IDLE STARTED
                # Laravel: if ($event->type == 'idleOn' && $flag1)
                if event_type == 'idleOn' and flag:
                    flag = False

                    # Clean timestamp
                    start_time = server_time.split('.')[0] + 'Z'

                    # Subtract 5 minutes from start (Laravel logic)
                    # Laravel: ->addMinutes(-5)
                    try:
                        start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                        start_dt = start_dt - timedelta(minutes=5)
                        start_time = start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
                    except Exception:
                        pass

                    current_stop = {
                        'startTime': start_time,
                        'startFuel': fuel,
                        'latitude': lat,
                        'longitude': lng,
                        'deviceId': device_id,
                    }

                # IDLE ENDED — idleOff OR ignitionOff while idling
                # Laravel: if ($event->type == 'idleOff' || ignitionOff && $flag1 == false)
                elif (event_type == 'idleOff' or event_type == 'ignitionOff') and not flag:
                    flag = True

                    # If first event, adjust start
                    if i == 1:
                        current_stop['startTime'] = from_time
                        current_stop['latitude'] = lat
                        current_stop['longitude'] = lng

                    end_time = server_time.split('.')[0] + 'Z'
                    current_stop['endTime'] = end_time

                    # Calculate duration in seconds
                    duration = self._calculate_duration(
                        current_stop.get('startTime', ''),
                        end_time
                    )
                    current_stop['duration'] = duration

                    # Calculate fuel consumed
                    # Laravel: abs($stop['endFuel'] - $stop['startFuel']) / 1000
                    end_fuel = fuel
                    current_stop['endFuel'] = end_fuel
                    start_fuel = current_stop.get('startFuel', 0)

                    if start_fuel and end_fuel:
                        spent = abs(end_fuel - start_fuel)
                        if spent > 0:
                            current_stop['spentFuel'] = round(spent / 1000, 2)
                        else:
                            current_stop['spentFuel'] = 'N/A'
                    else:
                        current_stop['spentFuel'] = 'N/A'

                    all_stops.append(dict(current_stop))
                    current_stop = {}

        return all_stops

    def _calculate_duration(self, start_time: str, end_time: str) -> int:
        """Calculate duration in seconds between two ISO timestamps."""
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            return int(abs((end_dt - start_dt).total_seconds()))
        except Exception:
            return 0
