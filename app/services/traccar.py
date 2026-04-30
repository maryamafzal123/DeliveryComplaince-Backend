import requests
from django.conf import settings
from typing import Optional


class TraccarService:

    @classmethod
    def _base_url(cls) -> str:
        return settings.TRACCAR_HOST

    @classmethod
    def _auth(cls) -> tuple:
        return (settings.TRACCAR_ADMIN_USER, settings.TRACCAR_ADMIN_PASS)

    # BASE REQUEST METHOD
    @classmethod
    def _request(
        cls,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        data: Optional[dict] = None
    ) -> dict:
        url = f"{cls._base_url()}{endpoint}"
        try:
            response = requests.request(
                method=method,
                url=url,
                params=params,
                json=data,
                headers={"Accept": "application/json"},
                auth=cls._auth(),
                timeout=10
            )
            return {
                "success": response.status_code in [200, 204],
                "status_code": response.status_code,
                "data": response.json() if response.content else {}
            }
        except requests.exceptions.ConnectionError:
            return {"success": False, "data": {}, "error": "GPS server unreachable"}
        except requests.exceptions.Timeout:
            return {"success": False, "data": {}, "error": "GPS server timeout"}
        except Exception as e:
            return {"success": False, "data": {}, "error": str(e)}

    # AUTH
    @classmethod
    def login(cls, username: str, password: str) -> dict:
        """
        POST /api/session (form data not JSON)
        Called by LoginView for dual auth.
        Returns traccar_id on success.
        """
        try:
            response = requests.post(
                f"{cls._base_url()}/api/session",
                data={"email": username, "password": password},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json"
                },
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "traccar_id": data.get("id"),
                    "data": data
                }
            return {"success": False, "error": "Invalid Traccar credentials"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "GPS server unreachable"}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "GPS server timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @classmethod
    def logout(cls) -> dict:
        return cls._request("DELETE", "/api/session")

    # DEVICES
    @classmethod
    def get_devices(cls, device_id: Optional[int] = None) -> dict:
        """
        GET /api/devices
        Returns all trucks. Used by: Fleet Dashboard.
        """
        params = {"id": device_id} if device_id else {}
        return cls._request("GET", "/api/devices", params=params)

    # GROUPS
    @classmethod
    def get_groups(cls, user_id: Optional[int] = None) -> dict:
        """
        GET /api/groups
        Returns truck groups. Used by: Fleet Dashboard.
        """
        params = {"userId": user_id} if user_id else {}
        return cls._request("GET", "/api/groups", params=params)

    # GEOFENCES
    @classmethod
    def get_geofences_by_group(cls, group_id: int) -> dict:
        """
        GET /api/geofences?groupId=X
        Returns all geofences for a specific group.
        Used by: Fleet Dashboard (for non-Pepsi users).
        """
        return cls._request("GET", "/api/geofences", params={"groupId": group_id})

    @classmethod
    def get_geofences(cls, user_id: Optional[int] = None) -> dict:
        params = {"userId": user_id} if user_id else {}
        return cls._request("GET", "/api/geofences", params=params)


    @classmethod
    def add_geofence(
        cls,
        name: str,
        area: str,
        description: str = "",
        color: str = "#000000"
    ) -> dict:
        """
        area format: "CIRCLE (31.5204 74.3587, 50)"
        Used by: save_dispatch mobile API
        """
        return cls._request("POST", "/api/geofences", data={
            "id": 0,
            "name": name,
            "description": description,
            "area": area,
            "calendarId": 0,
            "attributes": {"color": color}
        })

    @classmethod
    def update_geofence(
        cls,
        geofence_id: int,
        name: str,
        area: str,
        description: str = "",
        color: str = "#000000"
    ) -> dict:
        return cls._request("PUT", f"/api/geofences/{geofence_id}", data={
            "id": geofence_id,
            "name": name,
            "description": description,
            "area": area,
            "calendarId": 0,
            "attributes": {"color": color}
        })

    @classmethod
    def delete_geofence(cls, geofence_id: int) -> dict:
        return cls._request("DELETE", f"/api/geofences/{geofence_id}")

    # PERMISSIONS
    @classmethod
    def link_device_geofence(cls, device_id: int, geofence_id: int) -> dict:
        """
        Links truck to geofence.
        When truck enters → Traccar fires geofenceEnter event.
        """
        return cls._request("POST", "/api/permissions", data={
            "deviceId": device_id,
            "geofenceId": geofence_id
        })

    @classmethod
    def unlink_device_geofence(cls, device_id: int, geofence_id: int) -> dict:
        return cls._request("DELETE", "/api/permissions", data={
            "deviceId": device_id,
            "geofenceId": geofence_id
        })

    # POSITIONS
    @classmethod
    def get_positions(cls, device_id: Optional[int] = None) -> dict:
        """
        GET /api/positions
        Latest position of all devices.
        Used by: Fleet Dashboard live map.
        """
        params = {"deviceId": device_id} if device_id else {}
        return cls._request("GET", "/api/positions", params=params)

    # ⭐ NEW METHOD - Get multiple positions by IDs
    @classmethod
    def get_positions_by_ids(cls, position_ids: list) -> dict:
        """
        GET /api/positions?id=123&id=456&id=789
        Fetch multiple positions by their IDs in a single request.
        Used by: Route view for batch fetching event positions.
        
        Args:
            position_ids: List of position IDs [123, 456, 789]
        
        Returns:
            dict: {"success": bool, "data": [positions]}
        """
        if not position_ids:
            return {"success": True, "data": []}
        
        # Traccar API accepts multiple id params: ?id=1&id=2&id=3
        # We need to build this manually since params dict would overwrite
        url = f"{cls._base_url()}/api/positions"
        id_params = "&".join([f"id={pid}" for pid in position_ids])
        full_url = f"{url}?{id_params}"
        
        try:
            response = requests.get(
                full_url,
                headers={"Accept": "application/json"},
                auth=cls._auth(),
                timeout=10
            )
            return {
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "data": response.json() if response.content else []
            }
        except requests.exceptions.ConnectionError:
            return {"success": False, "data": [], "error": "GPS server unreachable"}
        except requests.exceptions.Timeout:
            return {"success": False, "data": [], "error": "GPS server timeout"}
        except Exception as e:
            return {"success": False, "data": [], "error": str(e)}

    # REPORTS
    @classmethod
    def get_report_route(cls, device_id: int, from_time: str, to_time: str) -> dict:
        """
        Every GPS position in time range.
        Used by: Speed chart, Route map, Driver score.
        time format: "2024-01-10T00:00:00.000Z"
        """
        return cls._request("GET", "/api/reports/route", params={
            "deviceId": device_id,
            "from": from_time,
            "to": to_time
        })

    @classmethod
    def get_report_trips(cls, device_id: int, from_time: str, to_time: str) -> dict:
        """Used by: Fleet Trip Report."""
        return cls._request("GET", "/api/reports/trips", params={
            "deviceId": device_id,
            "from": from_time,
            "to": to_time
        })

    @classmethod
    def get_report_stops(cls, device_id: int, from_time: str, to_time: str) -> dict:
        """Used by: Stop Report."""
        return cls._request("GET", "/api/reports/stops", params={
            "deviceId": device_id,
            "from": from_time,
            "to": to_time
        })

    @classmethod
    def get_report_events(
        cls,
        device_id: int,
        from_time: str,
        to_time: str,
        event_types: Optional[list] = None
    ) -> dict:
        """
        GET /api/reports/events
        Used by: Driver score, Violations, POI, Idle, Route stoppages.
        
        Args:
            device_id: Device ID
            from_time: ISO format timestamp
            to_time: ISO format timestamp
            event_types: List like ["alarm", "geofenceEnter", "ignitionOn", "ignitionOff"]
        
        Returns:
            dict: {"success": bool, "data": [events]}
        
        Note: Traccar accepts multiple 'type' params: ?type=alarm&type=ignitionOn
        """
        params = {
            "deviceId": device_id,
            "from": from_time,
            "to": to_time
        }
        
        # Build URL with multiple type params if provided
        if event_types:
            url = f"{cls._base_url()}/api/reports/events"
            base_params = f"deviceId={device_id}&from={from_time}&to={to_time}"
            type_params = "&".join([f"type={t}" for t in event_types])
            full_url = f"{url}?{base_params}&{type_params}"
            
            try:
                response = requests.get(
                    full_url,
                    headers={"Accept": "application/json"},
                    auth=cls._auth(),
                    timeout=15
                )
                return {
                    "success": response.status_code == 200,
                    "status_code": response.status_code,
                    "data": response.json() if response.content else []
                }
            except requests.exceptions.ConnectionError:
                return {"success": False, "data": [], "error": "GPS server unreachable"}
            except requests.exceptions.Timeout:
                return {"success": False, "data": [], "error": "GPS server timeout"}
            except Exception as e:
                return {"success": False, "data": [], "error": str(e)}
        else:
            return cls._request("GET", "/api/reports/events", params=params)

    @classmethod
    def get_report_summary(cls, device_id: int, from_time: str, to_time: str) -> dict:
        """
        Distance, max speed, avg speed.
        Traccar calculates everything server-side.
        Used by: Summary Report.
        """
        return cls._request("GET", "/api/reports/summary", params={
            "deviceId": device_id,
            "from": from_time,
            "to": to_time
        })

    # COMMANDS
    @classmethod
    def send_command(
        cls,
        device_id: int,
        command_type: str,
        attributes: Optional[dict] = None
    ) -> dict:
        """
        Used by: Engine kill feature.
        command_type: "engineStop" or "engineResume"
        """
        return cls._request("POST", "/api/commands/send", data={
            "id": 0,
            "deviceId": device_id,
            "type": command_type,
            "textChannel": False,
            "attributes": attributes or {},
            "description": ""
        })

# ADD THESE METHODS TO YOUR TraccarService CLASS
# Place them after the existing send_command method at the bottom

    @classmethod
    def get_position(cls, position_id: int) -> dict:
        """
        GET /api/positions?id=X
        Fetch a single position by ID.
        Used by: Commands (cut-off status check).
        """
        url = f"{cls._base_url()}/api/positions"
        full_url = f"{url}?id={position_id}"
        try:
            response = requests.get(
                full_url,
                headers={"Accept": "application/json"},
                auth=cls._auth(),
                timeout=10
            )
            return {
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "data": response.json() if response.content else []
            }
        except requests.exceptions.ConnectionError:
            return {"success": False, "data": [], "error": "GPS server unreachable"}
        except requests.exceptions.Timeout:
            return {"success": False, "data": [], "error": "GPS server timeout"}
        except Exception as e:
            return {"success": False, "data": [], "error": str(e)}

    @classmethod
    def get_commands(cls, device_id: int) -> dict:
        """
        GET /api/commands?deviceId=X
        Fetch saved commands available for a device.
        Used by: Engine cut-off feature.
        """
        return cls._request("GET", "/api/commands", params={"deviceId": device_id})

    @classmethod
    def send_saved_command(cls, command_id: int, device_id: int) -> dict:
        """
        POST /api/commands/send
        Send a saved command to a device by its ID.
        Used by: Engine cut-off trigger.

        Traccar responses:
            200 = sent immediately
            202 = queued (device offline)
            Other = failed
        """
        return cls._request("POST", "/api/commands/send", data={
            "id": command_id,
            "deviceId": device_id,
        })
