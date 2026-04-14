from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from app.permissions import IsAdmin

from .serializers import (
    AdminUserListSerializer,
    AdminUserDetailSerializer,
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
)

User = get_user_model()


class AdminUserListCreateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="[Admin] List all users",
        responses={200: AdminUserListSerializer(many=True)},
    )
    def get(self, request):
        users = User.objects.prefetch_related('groups').order_by('-created_at')
        serializer = AdminUserListSerializer(users, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="[Admin] Create a new user",
        request=AdminUserCreateSerializer,
        responses={201: AdminUserDetailSerializer},
    )
    def post(self, request):
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        user = User.objects.create_user(
            email=data['email'],
            password=data['password'],
            name=data.get('name', ''),
            email_verified_at=timezone.now(),
            traccar_username=data.get('traccar_username', ''),
            traccar_password=data.get('traccar_password', ''),
        )
        user.groups.set(data['roles'])  

        return Response(
            AdminUserDetailSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class AdminUserDetailView(APIView):
    permission_classes = [IsAdmin]

    def get_object(self, pk):
        return get_object_or_404(User.objects.prefetch_related('groups'), pk=pk)

    @extend_schema(
        summary="[Admin] Retrieve a user",
        responses={200: AdminUserDetailSerializer},
    )
    def get(self, request, pk):
        user = self.get_object(pk)
        return Response(AdminUserDetailSerializer(user).data)

    @extend_schema(
        summary="[Admin] Update a user",
        request=AdminUserUpdateSerializer,
        responses={200: AdminUserDetailSerializer},
    )
    def put(self, request, pk):
        user = self.get_object(pk)
        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        new_email = data["email"].strip().lower()
        old_email = (user.email or "").strip().lower()
        email_changed = new_email != old_email

        if email_changed and User.objects.filter(email=new_email).exclude(pk=pk).exists():
            return Response(
                {"email": "A user with this email already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.name = data["name"]
        user.email = new_email
        user.traccar_username = data.get("traccar_username", user.traccar_username)
        user.traccar_password = data.get("traccar_password", user.traccar_password)

        if data.get("password"):
            user.set_password(data["password"])

        # Admin-trusted policy: only mark verified when email is changed
        if email_changed:
            user.email_verified_at = timezone.now()

        user.save()
        user.groups.set(data["roles"])

        return Response(AdminUserDetailSerializer(user).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="[Admin] Delete a user",
        responses={204: None},
    )
    def delete(self, request, pk):
        user = self.get_object(pk)
        user.soft_delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class AdminUserRestoreView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        try:
            user = User.all_objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.deleted_at is None:
            return Response(
                {"error": "User is not deleted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Restore the user
        user.deleted_at = None
        user.save(update_fields=["deleted_at"])

        return Response(
            AdminUserDetailSerializer(user).data,
            status=status.HTTP_200_OK,
        )