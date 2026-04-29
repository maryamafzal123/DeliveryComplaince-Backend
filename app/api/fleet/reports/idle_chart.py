
from datetime import datetime, timedelta
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class FleetIdleChartView(APIView):
    """
    Idle Chart - Returns moving vs idling time summary for a vehicle.
    Used for pie/donut chart visualization.

    Endpoint: GET /api/fleet/reports/idle-chart/

    Query Params:
        - deviceId: Vehicle ID (required)
        - from: ISO timestamp (required)
        - to: ISO timestamp (required)

    Returns:
        {
            "success": true,
            "deviceName": "Truck-001",
            "movingMinutes": 180,       // minutes spent moving
            "idlingMinutes": 45,        // minutes spent idling
            "distanceKm": 125.5,        // total km driven
            "totalMinutes": 225,        // moving + idling
            "movingPercent": 80.0,      // % of time moving
            "idlingPercent": 20.0,      // % of time idling
        }
    """
    permission_classes = [IsFleetOrPepsi]
    IDLE_TIME_FACTOR = 300  # 5 minutes added to each idle period (Laravel logic)

    @extend_schema(
        parameters=[
            OpenApiParameter(name='deviceId', type=OpenApiTypes.INT, required=True),
            OpenApiParameter(name='from', type=OpenApiTypes.STR, required=True),
            OpenApiParameter(name='to', type=OpenApiTypes.STR, required=True),
        ]
    )
    def get(self, request):
        device_id = request.query_params.get('deviceId')
        from_time = request.query_params.get('from')
        to_time = request.query_params.get('to')

        if not device_id or not from_time or not to_time:
            return Response(
                {'success': False, 'error': 'deviceId, from, and to are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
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

        # Calculate diff in days for moving time calculation
        # Laravel: $diffDays = $toDay - $fromDay
        diff_seconds = int((to_dt - from_dt).total_seconds())

        # 1. Get device name
        device_response = TraccarService.get_devices(device_id=device_id)
        devices = device_response.get('data', []) if device_response['success'] else []
        device = devices[0] if devices else {}
        device_name = device.get('name', 'Unknown')

        # 2. Fetch events
        events_response = TraccarService.get_report_events(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
            event_types=['ignitionOn', 'ignitionOff', 'alarm']
        )

        moving_seconds = 0
        idling_seconds = 0

        if events_response['success']:
            events = events_response.get('data', [])

            if events:
                # 3. Get positions in chunks of 300
                position_ids = [e.get('positionId') for e in events if e.get('positionId')]
                all_positions = self._fetch_positions_in_chunks(position_ids)
                positions_map = {p['id']: p for p in all_positions}

                # 4. Filter and enrich events
                # Laravel: position_fetch() — keeps only ignition + idle alarms
                filtered_events = self._filter_and_enrich_events(events, positions_map)

                # 5. Calculate moving and idle time
                # Laravel: movingIdleCalculator()
                if filtered_events:
                    result = self._moving_idle_calculator(
                        filtered_events, from_time, to_time
                    )
                    moving_seconds = result['moving']
                    idling_seconds = result['idle']

        # 6. Get total distance from trips
        # Laravel: gps::reportTrips()
        distance_km = 0
        trips_response = TraccarService.get_report_trips(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )
        if trips_response['success']:
            trips = trips_response.get('data', [])
            total_distance = sum(t.get('distance', 0) for t in trips)
            distance_km = round(total_distance / 1000, 2)

        # 7. Get total stop duration
        # Laravel: gps::reportStops()
        stop_duration_ms = 0
        stops_response = TraccarService.get_report_stops(
            device_id=device_id,
            from_time=from_time,
            to_time=to_time,
        )
        if stops_response['success']:
            stops = stops_response.get('data', [])
            stop_duration_ms = sum(s.get('duration', 0) for s in stops)

        # 8. Recalculate moving time
        # Laravel: $moving = (($diffDays*86400) - ($stop_duration/1000)) - $idling
        stop_duration_seconds = stop_duration_ms / 1000
        moving_seconds = (diff_seconds - stop_duration_seconds) - idling_seconds
        moving_seconds = max(0, moving_seconds)  # prevent negative

        # Convert to minutes
        moving_minutes = round(moving_seconds / 60, 1)
        idling_minutes = round(idling_seconds / 60, 1)
        total_minutes = moving_minutes + idling_minutes

        # Calculate percentages
        if total_minutes > 0:
            moving_percent = round((moving_minutes / total_minutes) * 100, 1)
            idling_percent = round((idling_minutes / total_minutes) * 100, 1)
        else:
            moving_percent = 0
            idling_percent = 0

        return Response({
            'success': True,
            'deviceName': device_name,
            'movingMinutes': moving_minutes,
            'idlingMinutes': idling_minutes,
            'distanceKm': distance_km,
            'totalMinutes': total_minutes,
            'movingPercent': moving_percent,
            'idlingPercent': idling_percent,
        })

    def _fetch_positions_in_chunks(self, position_ids: list, chunk_size: int = 300) -> list:
        """Fetch positions in chunks of 300."""
        all_positions = []
        for i in range(0, len(position_ids), chunk_size):
            chunk = position_ids[i:i + chunk_size]
            response = TraccarService.get_positions_by_ids(chunk)
            if response['success']:
                all_positions.extend(response.get('data', []))
        return all_positions

    def _filter_and_enrich_events(self, events: list, positions_map: dict) -> list:
        """
        Filter events to only keep relevant ones and enrich with deviceTime.
        Laravel: position_fetch() method in IdleChartController

        Keeps:
        - ignitionOn
        - ignitionOff
        - alarm with type 'idle' → converts to idleOn/idleOff using io251
        - alarm with type 'powerCut' → converts to ignitionOff
        """
        filtered = []

        for event in events:
            pos_id = event.get('positionId')
            if not pos_id or pos_id not in positions_map:
                continue

            position = positions_map[pos_id]
            pos_attrs = position.get('attributes', {})
            event_type = event.get('type', '')
            alarm_type = event.get('attributes', {}).get('alarm', '')

            enriched = dict(event)
            # Use deviceTime from position (more accurate)
            enriched['serverTime'] = position.get('deviceTime', event.get('serverTime', ''))

            if event_type in ['ignitionOn', 'ignitionOff']:
                filtered.append(enriched)

            elif event_type == 'alarm':
                if alarm_type == 'idle':
                    # Check io251 to determine idleOn or idleOff
                    io251 = pos_attrs.get('io251')
                    if io251 is not None:
                        enriched['type'] = 'idleOn' if io251 == 1 else 'idleOff'
                        filtered.append(enriched)

                elif alarm_type == 'powerCut':
                    # Power cut = engine stopped
                    enriched['type'] = 'ignitionOff'
                    filtered.append(enriched)

        return filtered

    def _moving_idle_calculator(
        self,
        events: list,
        from_time: str,
        to_time: str
    ) -> dict:
        """
        Calculate total moving and idle seconds from events.
        Laravel: movingIdleCalculator() method

        Rules:
        - ignitionOn  → start moving timer
        - ignitionOff → stop moving timer, stop idle timer if active
        - idleOn      → start idle timer
        - idleOff     → stop idle timer
        - powerCut    → same as ignitionOff
        - 5 minute factor added to each idle period (IDLE_TIME_FACTOR)

        Events are sorted by time before processing.
        Only events within from_time to to_time are processed.
        """
        # Sort events by serverTime
        # Laravel: ksort($new_events) after indexing by strtotime
        try:
            from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
            to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
        except Exception:
            return {'moving': 0, 'idle': 0}

        # Filter events within time range and sort
        valid_events = []
        for event in events:
            server_time = event.get('serverTime', '')
            try:
                event_dt = datetime.fromisoformat(
                    server_time.split('.')[0].replace('Z', '+00:00').replace(' ', 'T')
                )
                if from_dt <= event_dt <= to_dt:
                    valid_events.append((event_dt, event))
            except Exception:
                continue

        valid_events.sort(key=lambda x: x[0])

        moving = 0
        moving_flag = False
        moving_start_time = from_dt

        idle = 0
        idle_flag = False
        idle_start_time = from_dt

        last_event = None

        for event_dt, event in valid_events:
            event_type = event.get('type', '')
            last_event = event_dt

            # IGNITION ON → start moving
            if event_type == 'ignitionOn' and not moving_flag:
                moving_flag = True
                moving_start_time = event_dt

            # IDLE ON → start idling
            if event_type == 'idleOn' and not idle_flag:
                idle_flag = True
                idle_start_time = event_dt

            # IGNITION OFF or POWER CUT → stop moving + stop idle
            if event_type in ['ignitionOff', 'powerCut']:
                if moving_flag:
                    moving_flag = False
                    moving += abs((event_dt - moving_start_time).total_seconds())

                if idle_flag:
                    idle_flag = False
                    idle += abs(
                        (event_dt - idle_start_time).total_seconds()
                    ) + self.IDLE_TIME_FACTOR

            # IDLE OFF → stop idling
            if event_type == 'idleOff':
                if idle_flag:
                    idle_flag = False
                    idle += abs(
                        (event_dt - idle_start_time).total_seconds()
                    ) + self.IDLE_TIME_FACTOR

        # Handle still-active flags at end of period
        if moving_flag and last_event:
            moving += abs((to_dt - moving_start_time).total_seconds())

        if idle_flag and last_event:
            idle += abs(
                (to_dt - idle_start_time).total_seconds()
            ) + self.IDLE_TIME_FACTOR

        return {
            'moving': max(0, int(moving)),
            'idle': max(0, int(idle)),
        }
