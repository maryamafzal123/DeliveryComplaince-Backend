from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True, min_length=8)
    password_confirmation = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["name", "email", "password", "password_confirmation"]
    def validate_email(self, value):
        return value.strip().lower()
    def validate(self, attrs):
        password = attrs.get("password")
        confirm = attrs.pop("password_confirmation")

        if password != confirm:
            raise serializers.ValidationError(
                {"password": "Passwords do not match."}
            )

        validate_password(password)
        return attrs

    def create(self, validated_data):
        email = validated_data["email"]

        return User.objects.create_user(
            username=email,   
            **validated_data
        )

class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    def validate_email(self, value):
            return value.strip().lower()

class ForgotPasswordSerializer(serializers.Serializer):

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()


class ResetPasswordSerializer(serializers.Serializer):

    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)
    password_confirmation = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        password = attrs.get("password")
        confirm = attrs.pop("password_confirmation")

        if password != confirm:
            raise serializers.ValidationError(
                {"password": "Passwords do not match."}
            )

        validate_password(password)

        return attrs


class UserResponseSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "email",
            "email_verified_at",
            "traccar_id",
            "created_at",
        ]
        read_only_fields = fields
class TokenSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()

class RegisterResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    message = serializers.CharField()
    user = UserResponseSerializer()
    tokens = TokenSerializer()

class LoginResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    user = UserResponseSerializer()
    tokens = TokenSerializer()