
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class Stack:
    
    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)

    def pop(self):
        if self._items:
            return self._items.pop()
        return None

    def top(self):
        if self._items:
            return self._items[-1]
        return None

    def is_empty(self):
        return len(self._items) == 0


class FleetPoiReportView(APIView):


    permission_classes = [IsFleetOrPepsi]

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

        # 1. Get device names map
        all_devices_response = TraccarService.get_devices()
        device_names = {}
        if all_devices_response['success']:
            for dev in all_devices_response.get('data', []):
                device_names[dev['id']] = dev.get('name', f"Device {dev['id']}")

        # 2. Fetch geofenceEnter and geofenceExit events for all devices
        all_events = []
        for device_id in device_ids:
            events_response = TraccarService.get_report_events(
                device_id=device_id,
                from_time=from_time,
                to_time=to_time,
                event_types=['geofenceEnter', 'geofenceExit']
            )
            if events_response['success']:
                all_events.extend(events_response.get('data', []))

        if not all_events:
            return Response({
                'success': True,
                'totalEvents': 0,
                'geofences': {},
                'events': [],
                'message': 'No geofence events found for the selected vehicles and date range.'
            })

        # 3. Get positions for all events
        position_ids = [e.get('positionId') for e in all_events if e.get('positionId')]
        all_positions = self._fetch_positions_in_chunks(position_ids)
        positions_map = {p['id']: p for p in all_positions}

        # 4. Enrich events with position data
        # Laravel: foreach events → add lat/lng/deviceTime from positions
        enriched_events = []
        for event in all_events:
            pos_id = event.get('positionId')
            if not pos_id or pos_id not in positions_map:
                continue

            position = positions_map[pos_id]
            device_time = position.get('deviceTime', event.get('serverTime', ''))
            # Clean timestamp
            device_time = device_time.split('.')[0] + 'Z'

            enriched_events.append({
                'deviceId': event.get('deviceId'),
                'type': event.get('type'),
                'geofenceId': event.get('geofenceId'),
                'latitude': position.get('latitude', 0),
                'longitude': position.get('longitude', 0),
                'deviceTime': device_time,
            })

        if not enriched_events:
            return Response({
                'success': True,
                'totalEvents': 0,
                'geofences': {},
                'events': [],
                'message': 'Could not fetch position data for events.'
            })

        # 5. Sort all events by deviceTime
        # Laravel: ksort($new_arr) after indexing by strtotime
        enriched_events.sort(key=lambda e: e.get('deviceTime', ''))

        # 6. Group events by device
        # Laravel: $arr1[$arr['deviceId']][] = $arr
        events_by_device = {}
        for event in enriched_events:
            device_id = event['deviceId']
            if device_id not in events_by_device:
                events_by_device[device_id] = []
            events_by_device[device_id].append(event)

        # 7. Get geofences info for names
        geofences_map = self._get_geofences_map()

        # 8. Match enter/exit pairs using Stack per device
        # Laravel: Stack logic in poidetails()
        paired_events = []
        for device_id, device_events in events_by_device.items():
            pairs = self._match_enter_exit_pairs(device_events)
            device_name = device_names.get(device_id, f"Device {device_id}")

            for pair in pairs:
                # Get geofence name from geofences map
                enter_geo_id = pair.get('enterGeofenceId')
                exit_geo_id = pair.get('exitGeofenceId')
                geofence_id = (enter_geo_id if enter_geo_id != 'N/A' else None) or exit_geo_id
                geofence_info = geofences_map.get(geofence_id, {})
                geofence_name = geofence_info.get('name', f"Geofence {geofence_id}")  
                geofence_info = geofences_map.get(geofence_id, {})
                geofence_name = geofence_info.get('name', f"Geofence {geofence_id}")

                paired_events.append({
                    'deviceId': device_id,
                    'deviceName': device_name,
                    'enterTime': pair.get('enterTime', 'N/A'),
                    'exitTime': pair.get('exitTime', 'N/A'),
                    'enterLat': pair.get('enterLat', 'N/A'),
                    'enterLng': pair.get('enterLng', 'N/A'),
                    'exitLat': pair.get('exitLat', 'N/A'),
                    'exitLng': pair.get('exitLng', 'N/A'),
                    'enterGeofenceId': pair.get('enterGeofenceId', 'N/A'),
                    'exitGeofenceId': pair.get('exitGeofenceId', 'N/A'),
                    'geofenceName': geofence_name,
                })

        # Sort final events by enterTime
        paired_events.sort(key=lambda e: e.get('enterTime') or '')

        return Response({
            'success': True,
            'totalEvents': len(paired_events),
            'geofences': geofences_map,
            'events': paired_events,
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

    def _get_geofences_map(self) -> dict:
        """
        Fetch all geofences and return as dict keyed by ID.
        Laravel: gps::geofences() → builds $geofence_list
        """
        geofences_map = {}
        response = TraccarService.get_geofences()
        if response['success']:
            for geo in response.get('data', []):
                geo_id = geo.get('id')
                attrs = geo.get('attributes', {})
                geofences_map[geo_id] = {
                    'name': geo.get('name', f"Geofence {geo_id}"),
                    'area': geo.get('area', ''),
                    'color': attrs.get('color', '#008000'),
                }
        return geofences_map

    def _match_enter_exit_pairs(self, events: list) -> list:
        """
        Match geofenceEnter with geofenceExit using a Stack.
        Laravel: Stack logic in poidetails()

        Rules:
        - geofenceEnter → push to stack
        - geofenceExit:
            - If stack has matching enter → pop and pair
            - If stack is empty → pair with N/A enter
        - After all events, if stack has remaining enters → pair with N/A exit
        """
        stack = Stack()
        pairs = []

        for event in events:
            event_type = event.get('type')

            if event_type == 'geofenceEnter':
                # Push enter event to stack
                stack.push({
                    'enterTime': event['deviceTime'],
                    'enterLat': event['latitude'],
                    'enterLng': event['longitude'],
                    'enterGeofenceId': event['geofenceId'],
                })

            elif event_type == 'geofenceExit':
                exit_data = {
                    'exitTime': event['deviceTime'],
                    'exitLat': event['latitude'],
                    'exitLng': event['longitude'],
                    'exitGeofenceId': event['geofenceId'],
                }

                if not stack.is_empty():
                    # Pop matching enter from stack
                    enter_data = stack.pop()
                    pairs.append({**enter_data, **exit_data})
                else:
                    # No matching enter — Laravel: enter = N/A
                    pairs.append({
                        'enterTime': 'N/A',
                        'enterLat': 'N/A',
                        'enterLng': 'N/A',
                        'enterGeofenceId': 'N/A',
                        **exit_data,
                    })

        # Remaining unmatched enters in stack — Laravel: exit = N/A
        while not stack.is_empty():
            enter_data = stack.pop()
            pairs.append({
                **enter_data,
                'exitTime': 'N/A',
                'exitLat': 'N/A',
                'exitLng': 'N/A',
                'exitGeofenceId': 'N/A',
            })

        return pairs
