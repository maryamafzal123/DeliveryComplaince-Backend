from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class NormalizeEmailMixin:
    def validate_email(self, value):
        return value.strip().lower()


class PasswordConfirmationMixin:
    def validate(self, attrs):
        password = attrs.get("password")
        confirm = attrs.pop("password_confirmation")

        if password != confirm:
            raise serializers.ValidationError(
                {"password": "Passwords do not match."}
            )

        validate_password(password)
        return attrs


class LoginSerializer(NormalizeEmailMixin, serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"}
    )


class ForgotPasswordSerializer(NormalizeEmailMixin, serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(PasswordConfirmationMixin, serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirmation = serializers.CharField(write_only=True)


class UserResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "email",
            "traccar_id",
            "created_at",
        ]
        read_only_fields = fields


class TokenSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    user = UserResponseSerializer()
    tokens = TokenSerializer()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
