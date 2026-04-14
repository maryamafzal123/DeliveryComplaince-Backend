from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from app.permissions import IsFleetOrPepsi
from app.services.traccar import TraccarService


class FleetTripReportView(APIView):
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_id or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = TraccarService.get_report_trips(
            device_id=int(device_id),
            from_time=from_time,
            to_time=to_time,
        )

        if not response["success"]:
            return Response(
                {"error": "Failed to fetch trips."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "success": True,
            "trips": response.get("data", []),
        })


class FleetStopReportView(APIView):
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_id or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = TraccarService.get_report_stops(
            device_id=int(device_id),
            from_time=from_time,
            to_time=to_time,
        )

        if not response["success"]:
            return Response(
                {"error": "Failed to fetch stops."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "success": True,
            "stops": response.get("data", []),
        })


class FleetSummaryReportView(APIView):
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_id or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = TraccarService.get_report_summary(
            device_id=int(device_id),
            from_time=from_time,
            to_time=to_time,
        )

        if not response["success"]:
            return Response(
                {"error": "Failed to fetch summary."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "success": True,
            "summary": response.get("data", []),
        })


class FleetRouteView(APIView):
    permission_classes = [IsFleetOrPepsi]

    def get(self, request):
        device_id = request.query_params.get("deviceId")
        from_time = request.query_params.get("from")
        to_time = request.query_params.get("to")

        if not device_id or not from_time or not to_time:
            return Response(
                {"error": "deviceId, from, and to are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = TraccarService.get_report_route(
            device_id=int(device_id),
            from_time=from_time,
            to_time=to_time,
        )

        if not response["success"]:
            return Response(
                {"error": "Failed to fetch route."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "success": True,
            "route": response.get("data", []),
        })