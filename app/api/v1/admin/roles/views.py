from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from app.permissions import IsAdmin
from .serializers import (
    AdminRoleSerializer,
    AdminRoleCreateSerializer,
    AdminRoleUpdateSerializer,
)


class AdminRoleListCreateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="[Admin] List all roles",
        responses={200: AdminRoleSerializer(many=True)},
    )
    def get(self, request):
        roles = Group.objects.order_by('name')
        return Response(AdminRoleSerializer(roles, many=True).data)

    @extend_schema(
        summary="[Admin] Create a new role",
        request=AdminRoleCreateSerializer,
        responses={201: AdminRoleSerializer},
    )
    def post(self, request):
        serializer = AdminRoleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        return Response(
            AdminRoleSerializer(role).data,
            status=status.HTTP_201_CREATED,
        )


class AdminRoleDetailView(APIView):
    permission_classes = [IsAdmin]

    def get_object(self, pk):
        return get_object_or_404(Group, pk=pk)

    @extend_schema(
        summary="[Admin] Retrieve a role",
        responses={200: AdminRoleSerializer},
    )
    def get(self, request, pk):
        role = self.get_object(pk)
        return Response(AdminRoleSerializer(role).data)

    @extend_schema(
        summary="[Admin] Update a role",
        request=AdminRoleUpdateSerializer,
        responses={200: AdminRoleSerializer},
    )
    def put(self, request, pk):
        role = self.get_object(pk)
        serializer = AdminRoleUpdateSerializer(role, data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        return Response(AdminRoleSerializer(role).data)
