import logging
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib.auth import authenticate

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from drf_spectacular.utils import extend_schema
from app.services.traccar import TraccarService
from .serializers import (
    LoginSerializer,
    UserResponseSerializer,
    LoginResponseSerializer,
    LogoutSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class LoginThrottle(AnonRateThrottle):
    rate = "5/minute"

class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(
        summary="User login",
        description="Authenticate with email and password. Returns JWT tokens.",
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            401: {"error": "Invalid credentials"},
            403: {"error": "Account deactivated or no role assigned"},
            502: {"error": "GPS server not responding"},
        }
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        # ── CHANGE 1: Check deleted_at BEFORE authenticate() ──
        # UserManager filters out deleted users, so authenticate() returns
        # None for them — giving a misleading "Invalid credentials" error.
        # all_objects has no filter so it sees everyone including deleted users.
        try:
            db_user = User.all_objects.get(email=email)
            if db_user.deleted_at is not None:
                return Response(
                    {"error": "Account has been deactivated. Contact administrator."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        except User.DoesNotExist:
            pass  # User doesn't exist at all — let authenticate() handle it

        user = authenticate(request, username=email, password=password)

        if not user:
            return Response(
                {"error": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # ── Traccar auth (only if credentials are set) ──
        if user.traccar_username and user.traccar_password:
            traccar_response = TraccarService.login(
                user.traccar_username,
                user.traccar_password,
            )
            if not traccar_response["success"]:
                return Response(
                    {"error": traccar_response.get("error", "GPS server not responding.")},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            if not user.traccar_id and traccar_response.get("traccar_id"):
                user.traccar_id = traccar_response["traccar_id"]
                user.save(update_fields=["traccar_id"])

        # ── JWT with roles ──
        refresh = RefreshToken.for_user(user)
        roles = list(user.groups.values_list('name', flat=True))

        if not roles:
            return Response(
                {"error": "No role assigned. Contact administrator."},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh["roles"] = roles

        return Response(
            {
                "success": True,
                "user": UserResponseSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="User logout",
        description="Blacklists the refresh token.",
        request=LogoutSerializer,
        responses={
            200: {"success": True, "message": "Logged out successfully."},
            400: {"error": "Invalid or missing refresh token"},
        }
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"error": "Invalid or expired token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        
        try:
            TraccarService.logout()
        except Exception:
            logger.warning("Traccar logout failed, continuing anyway.")

        return Response(
            {"success": True, "message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )
