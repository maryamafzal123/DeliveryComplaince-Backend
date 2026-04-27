"""
Fleet Commands Controller
Remote engine cut-off (immobilizer) control via Traccar.

Logic:
1. cutOffStatus - Check current immobilizer status of a vehicle
2. cutOffTrigger - Send engine ON/OFF command to vehicle

Access: Fleet role only
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class FleetCutOffStatusView(APIView):
    """
    Get current immobilizer status for a vehicle.

    Checks the last GPS position's 'out1' attribute:
        -1 = Unknown (no data)
         0 = Normal (engine can start)
         1 = Immobilized (engine cut off)

    Also checks 'result' attribute for DOUT1 confirmation.

    Endpoint: GET /api/fleet/commands/cutoff-status/
    Query Params:
        - deviceId: Vehicle ID (required)
    """
    permission_classes = [IsFleetOrPepsi]

    @extend_schema(
        parameters=[
            OpenApiParameter(name='deviceId', type=OpenApiTypes.INT, required=True),
        ]
    )
    def get(self, request):
        device_id = request.query_params.get("deviceId")

        if not device_id:
            return Response(
                {"success": False, "error": "deviceId is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
        except ValueError:
            return Response(
                {"success": False, "error": "deviceId must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Get device name
        all_devices_response = TraccarService.get_devices()
        device_name = ""
        if all_devices_response["success"]:
            for dev in all_devices_response.get("data", []):
                if dev.get("id") == device_id:
                    device_name = dev.get("name", "")
                    break

        # 2. Get specific device to find positionId
        device_response = TraccarService.get_devices(device_id=device_id)
        if not device_response["success"]:
            return Response(
                {"success": False, "error": "Failed to fetch device."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        devices = device_response.get("data", [])
        if not devices:
            return Response(
                {"success": False, "error": "Device not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        device = devices[0]
        out1 = -1  # Default: unknown

        # 3. Get last position to check out1 attribute
        position_id = device.get("positionId")
        if position_id:
            position_response = TraccarService.get_position(position_id)
            if position_response["success"]:
                positions = position_response.get("data", [])
                if positions:
                    position = positions[0]
                    attributes = position.get("attributes", {})

                    # Check out1 attribute
                    if "out1" in attributes:
                        out1 = 1 if attributes["out1"] else 0

                    # Check result attribute for DOUT1 confirmation
                    # Laravel: $result = explode(' ', $result)[0]
                    #          $result = explode(':', $result)
                    #          if $result[0] == 'DOUT1': out1 = (int)$result[1]
                    result = attributes.get("result", "")
                    if result:
                        try:
                            result_part = result.split(" ")[0]
                            result_parts = result_part.split(":")
                            if len(result_parts) > 1 and result_parts[0] == "DOUT1":
                                out1 = int(result_parts[1])
                        except Exception:
                            pass

        # 4. Get available commands for this device
        available_commands = self._get_available_commands(device_id)

        return Response({
            "success": True,
            "deviceId": device_id,
            "deviceName": device_name,
            "currentStatus": out1,
            # Status meaning:
            # -1 = Unknown
            #  0 = Normal (not immobilized)
            #  1 = Immobilized (engine cut off)
            "statusLabel": {
                -1: "Unknown",
                0: "Normal",
                1: "Immobilized"
            }.get(out1, "Unknown"),
            "availableCommands": available_commands,
        })

    def _get_available_commands(self, device_id: int) -> list:
        """
        Fetch available commands for device.
        Filter only Teltonika Engine ON/OFF commands.
        Laravel: filters 'Teltonika Engine OFF' and 'Teltonika Engine ON'
        """
        commands_response = TraccarService.get_commands(device_id=device_id)
        available = []

        if commands_response["success"]:
            commands = commands_response.get("data", [])
            for command in commands:
                description = command.get("description", "")
                if description in ["Teltonika Engine OFF", "Teltonika Engine ON"]:
                    available.append({
                        "id": command.get("id"),
                        "type": command.get("type"),
                        "description": description,
                        "attributes": command.get("attributes", {}),
                    })

        return available


class FleetCutOffTriggerView(APIView):
    """
    Send engine cut-off or resume command to a vehicle.

    Responses from Traccar:
        200 = Command sent successfully
        202 = Command queued (device offline, will send when online)
        Other = Failed

    Endpoint: POST /api/fleet/commands/cutoff-trigger/
    Body:
        {
            "deviceId": 1057,
            "commandId": 5   // ID from availableCommands list
        }
    """
    permission_classes = [IsFleetOrPepsi]

    @extend_schema(
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "deviceId": {"type": "integer"},
                    "commandId": {"type": "integer"},
                },
                "required": ["deviceId", "commandId"]
            }
        }
    )
    def post(self, request):
        device_id = request.data.get("deviceId")
        command_id = request.data.get("commandId")

        if not device_id or not command_id:
            return Response(
                {"success": False, "error": "deviceId and commandId are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = int(device_id)
            command_id = int(command_id)
        except (ValueError, TypeError):
            return Response(
                {"success": False, "error": "deviceId and commandId must be numbers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Get available commands and find the selected one
        commands_response = TraccarService.get_commands(device_id=device_id)
        if not commands_response["success"]:
            return Response(
                {"success": False, "error": "Failed to fetch available commands."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Find the command by ID
        selected_command = None
        for command in commands_response.get("data", []):
            if command.get("id") == command_id:
                description = command.get("description", "")
                if description in ["Teltonika Engine OFF", "Teltonika Engine ON"]:
                    selected_command = command
                    break

        if not selected_command:
            return Response(
                {"success": False, "error": "Command not found or not allowed."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 2. Send the command
        result = TraccarService.send_saved_command(
            command_id=selected_command["id"],
            device_id=device_id,
        )

        traccar_status = result.get("status_code", 0)

        if traccar_status == 200:
            return Response({
                "success": True,
                "message": "Command sent successfully.",
                "commandSent": selected_command.get("description"),
                "traccarStatus": 200,
            })
        elif traccar_status == 202:
            return Response({
                "success": True,
                "message": "Command queued. Device is offline — will execute when online.",
                "commandSent": selected_command.get("description"),
                "traccarStatus": 202,
            })
        else:
            return Response({
                "success": False,
                "error": "Failed to send command.",
                "traccarStatus": traccar_status,
            }, status=status.HTTP_502_BAD_GATEWAY)
