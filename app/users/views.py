import logging
from django.utils import timezone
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
from rest_framework.exceptions import ValidationError

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from rest_framework.throttling import AnonRateThrottle

from drf_spectacular.utils import extend_schema
from app.services.traccar import TraccarService
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
    UserResponseSerializer,
    RegisterResponseSerializer,
    LoginResponseSerializer,
    LogoutSerializer
)

User = get_user_model()

class LoginThrottle(AnonRateThrottle):
    rate = "5/minute"

class ForgotPasswordThrottle(AnonRateThrottle):
    rate = "3/minute"

class RegisterThrottle(AnonRateThrottle):
    rate = "3/minute"


logger = logging.getLogger(__name__)

class RegisterView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [RegisterThrottle]

    @extend_schema(
        summary="Register a new user",
        description="Creates a new user account and sends a verification email.",
        request=RegisterSerializer,
        responses={
            201: RegisterResponseSerializer,
            400: {"error": "Validation errors"}
        }
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                user = serializer.save()

                def send_verification_email():
                    uid = urlsafe_base64_encode(force_bytes(user.pk))
                    token = default_token_generator.make_token(user)
                    verify_link = f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"
                    try:
                        send_mail(
                            subject="Verify your email",
                            message=f"Click to verify: {verify_link}",
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[user.email],
                            fail_silently=False,
                        )
                    except Exception:
                        logger.exception("Verification email failed for user %s", user.pk)

                transaction.on_commit(send_verification_email)

        except Exception:
            logger.exception("User creation failed during registration")
            return Response(
                {
                    "success": False,
                    "message": "Registration failed. Please try again.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "Registration successful. Please verify your email before logging in.",
                "user": UserResponseSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )
        
class LoginView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(
        summary="User login",
        description="Authenticate with email and password. Returns JWT tokens on success.",
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            401: {"error": "Invalid credentials or account disabled"},
            403: {"error": "Email not verified"}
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
                {"error": "Account has been deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.email_verified_at:
            return Response(
                {"error": "Email not verified."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.traccar_username and user.traccar_password:
            traccar_response = TraccarService.login(
                user.traccar_username,
                user.traccar_password,
            )

            if not traccar_response["success"]:
                return Response(
                    {"error": traccar_response.get("message", "GPS server not responding.")},
                    status=status.HTTP_502_BAD_GATEWAY, 
                )

            if not user.traccar_id and traccar_response.get("traccar_id"):
                user.traccar_id = traccar_response["traccar_id"]
                user.save(update_fields=["traccar_id"])

        refresh = RefreshToken.for_user(user)
        group = user.groups.first()
        if group:
            refresh['role'] = group.name
        else:
            
            raise ValidationError("No role assigned to the user. Please assign a valid role before login.")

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
        description="Logs out the user by blacklisting the refresh token",
        request=LogoutSerializer,
        responses={
            200: {"success": True, "message": "Logged out successfully."},
            400: {"error": "Invalid or missing refresh token"}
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
        description="Request a password reset link via email.",
        request=ForgotPasswordSerializer,
        responses={
            200: {"success": True, "message": "Reset link sent if email exists."},
            400: {"error": "Invalid request"}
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
                f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
            )

            def send_reset_email():
                try:
                    send_mail(
                        subject="Password Reset Request",
                        message=(
                            f"Hi {user.name or user.email},\n\n"
                            f"Click the link below to reset your password:\n\n"
                            f"{reset_link}\n\n"
                            f"This link expires in 1 hour.\n\n"
                            f"If you did not request this, ignore this email."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=True,
                    )
                except Exception:
                    logger.exception("Password reset email failed for user %s", user.pk)

            transaction.on_commit(send_reset_email)

        return Response(
            {"success": True, "message": "If this email exists, a reset link has been sent."},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Reset password",
        description="Reset a user's password using a valid reset link.",
        request=ResetPasswordSerializer,
        responses={
            200: {"success": True, "message": "Password reset successful."},
            400: {"error": "Invalid or expired reset link"}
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

        tokens = OutstandingToken.objects.filter(user=user)
        BlacklistedToken.objects.bulk_create(
            [BlacklistedToken(token=t) for t in tokens],
            ignore_conflicts=True,
        )  

        return Response(
            {"success": True, "message": "Password reset successful. You can now log in."},
            status=status.HTTP_200_OK,
        )

class VerifyEmailView(APIView):

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Verify email",
        description="Verifies a user's email using the verification link sent after registration.",
        request=VerifyEmailSerializer,
        responses={
            200: {"success": True, "message": "Email verified successfully or already verified."},

            400: {
                "error": [
                    "Invalid verification link",
                    "Verification link expired or invalid"
                ]
            }
        }
)
    
    def post(self, request):
        
        serializer = VerifyEmailSerializer(data=request.data)  
        serializer.is_valid(raise_exception=True) 
        
        uid = serializer.validated_data["uid"]             
        token = serializer.validated_data["token"] 


        if not uid or not token:
            return Response(
                {"error": "Invalid verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user_pk = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_pk)
        except (User.DoesNotExist, ValueError, TypeError):
            return Response(
                {"error": "Invalid verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"error": "Verification link is invalid or has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.email_verified_at:
            return Response(
                {"success": True, "message": "Email already verified."},
                status=status.HTTP_200_OK,
            )

        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])

        return Response(
            {"success": True, "message": "Email verified successfully."},
            status=status.HTTP_200_OK,
        )
        
class ResendVerificationEmailView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [RegisterThrottle]

    def post(self, request):
        email = request.data.get("email")
        user = User.objects.filter(email=email).first()

        if user and not user.email_verified_at:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            verify_link = f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"

            def send_email():
                try:
                    send_mail(
                        subject="Verify your email",
                        message=f"Click to verify: {verify_link}",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[user.email],
                        fail_silently=False,
                    )
                except Exception:
                    logger.exception("Resend verification email failed for user %s", user.pk)

            transaction.on_commit(send_email)

        return Response(
            {"success": True, "message": "If this email exists and is unverified, a new verification email has been sent."},
            status=status.HTTP_200_OK,
        )
        