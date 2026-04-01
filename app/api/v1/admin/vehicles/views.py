from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from app.permissions import IsAdmin
from app.services.traccar import TraccarService
from app.models import Vehicle
from .serializers import (
    AdminVehicleListSerializer,
    AdminVehicleDetailSerializer,
    AdminVehicleCreateSerializer,
    AdminVehicleUpdateSerializer,
)


class AdminVehicleTraccarDevicesView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="[Admin] List all Traccar devices",
        description="Fetches all GPS devices from Traccar. Used to populate the dropdown when adding/editing a vehicle.",
        responses={200: None},
    )
    def get(self, request):
        response = TraccarService.get_devices()
        if not response['success']:
            return Response(
                {'error': response.get('error', 'Could not fetch devices from Traccar.')},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(response.get('data', []))


class AdminVehicleListCreateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="[Admin] List all vehicles",
        responses={200: AdminVehicleListSerializer(many=True)},
    )
    def get(self, request):
        vehicles = Vehicle.objects.order_by('-created_at')
        serializer = AdminVehicleListSerializer(vehicles, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="[Admin] Create a new vehicle",
        request=AdminVehicleCreateSerializer,
        responses={201: AdminVehicleDetailSerializer},
    )
    def post(self, request):
        serializer = AdminVehicleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vehicle = serializer.save()
        return Response(
            AdminVehicleDetailSerializer(vehicle).data,
            status=status.HTTP_201_CREATED,
        )


class AdminVehicleDetailView(APIView):
    permission_classes = [IsAdmin]

    def get_object(self, pk):
        return get_object_or_404(Vehicle.objects, pk=pk)

    @extend_schema(
        summary="[Admin] Retrieve a vehicle",
        responses={200: AdminVehicleDetailSerializer},
    )
    def get(self, request, pk):
        vehicle = self.get_object(pk)
        return Response(AdminVehicleDetailSerializer(vehicle).data)

    @extend_schema(
        summary="[Admin] Update a vehicle",
        request=AdminVehicleUpdateSerializer,
        responses={200: AdminVehicleDetailSerializer},
    )
    def put(self, request, pk):
        vehicle = self.get_object(pk)
        serializer = AdminVehicleUpdateSerializer(vehicle, data=request.data)
        serializer.is_valid(raise_exception=True)
        vehicle = serializer.save()
        return Response(AdminVehicleDetailSerializer(vehicle).data)

    @extend_schema(
        summary="[Admin] Delete a vehicle",
        responses={204: None},
    )
    def delete(self, request, pk):
        vehicle = self.get_object(pk)
        vehicle.soft_delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
