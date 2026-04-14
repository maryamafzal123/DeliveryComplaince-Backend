import logging
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.conf import settings
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.contrib.auth import authenticate
from django.db import transaction

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

from drf_spectacular.utils import extend_schema
from app.services.traccar import TraccarService
from .serializers import (
    LoginSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    UserResponseSerializer,
    LoginResponseSerializer,
    LogoutSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class LoginThrottle(AnonRateThrottle):
    rate = "5/minute"

class ForgotPasswordThrottle(AnonRateThrottle):
    rate = "3/minute"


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

        user = authenticate(request, username=email, password=password)

        if not user:
            return Response(
                {"error": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.deleted_at is not None:
            return Response(
                {"error": "Account has been deactivated. Contact administrator."},
                status=status.HTTP_403_FORBIDDEN,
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
        return Response(
            {"success": True, "message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ForgotPasswordThrottle]

    @extend_schema(
        summary="Forgot password",
        description="Sends a password reset link to the user's email.",
        request=ForgotPasswordSerializer,
        responses={
            200: {"success": True, "message": "Reset link sent if email exists."},
        }
    )
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.filter(email=email).first()

        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_link = (
                f"{settings.FRONTEND_URL}/reset-password"
                f"?uid={uid}&token={token}"
            )

            def send_reset_email():
                try:
                    send_mail(
                        subject="Password Reset Request",
                        message=(
                            f"Hi {user.name or user.email},\n\n"
                            f"Click to reset your password:\n\n"
                            f"{reset_link}\n\n"
                            f"This link expires in 1 hour.\n\n"
                            f"If you did not request this, ignore this email."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=True,
                    )
                except Exception:
                    logger.exception(
                        "Password reset email failed for user %s", user.pk
                    )

            transaction.on_commit(send_reset_email)

        return Response(
            {
                "success": True,
                "message": "If this email exists, a reset link has been sent.",
            },
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Reset password",
        description="Set a new password using the reset link.",
        request=ResetPasswordSerializer,
        responses={
            200: {"success": True, "message": "Password reset successful."},
            400: {"error": "Invalid or expired reset link"},
        }
    )
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uid = serializer.validated_data["uid"]
        token = serializer.validated_data["token"]
        password = serializer.validated_data["password"]

        try:
            user_pk = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_pk)
        except (User.DoesNotExist, ValueError, TypeError):
            return Response(
                {"error": "Invalid reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"error": "Reset link is invalid or has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(password)
        user.save(update_fields=["password"])

        # Blacklist all tokens → forces re-login on all devices
        tokens = OutstandingToken.objects.filter(user=user)
        BlacklistedToken.objects.bulk_create(
            [BlacklistedToken(token=t) for t in tokens],
            ignore_conflicts=True,
        )

        return Response(
            {
                "success": True,
                "message": "Password reset successful. You can now log in.",
            },
            status=status.HTTP_200_OK,
        )