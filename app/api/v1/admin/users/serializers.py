from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class AdminUserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ['id', 'name']


class AdminUserListSerializer(serializers.ModelSerializer):
    """Used for listing users — lightweight."""
    roles = AdminUserRoleSerializer(source='groups', many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'name',
            'email',
            'traccar_username',
            'traccar_id',
            'roles',
            'is_active',
            'created_at',
        ]
        read_only_fields = fields


class AdminUserDetailSerializer(serializers.ModelSerializer):
    """Used for retrieving a single user — full detail."""
    roles = AdminUserRoleSerializer(source='groups', many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'name',
            'email',
            'traccar_username',
            'traccar_id',
            'roles',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class AdminUserCreateSerializer(serializers.Serializer):
    """Used when admin creates a new user."""
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    traccar_username = serializers.CharField(max_length=255, required=False, allow_blank=True)
    traccar_password = serializers.CharField(max_length=255, required=False, allow_blank=True, write_only=True)
    roles = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True,
    )

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_roles(self, value):
        if not value:
            raise serializers.ValidationError("At least one role must be assigned.")
        return value


class AdminUserUpdateSerializer(serializers.Serializer):
    """Used when admin updates an existing user. Password is optional."""
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, required=False, allow_blank=True)
    traccar_username = serializers.CharField(max_length=255, required=False, allow_blank=True)
    traccar_password = serializers.CharField(max_length=255, required=False, allow_blank=True, write_only=True)
    roles = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True,
    )

def validate_email(self, value):
    value = value.strip().lower()
    # Check ALL users including soft-deleted
    existing = User.all_objects.filter(email=value).first()
    if existing:
        if existing.deleted_at is not None:
            raise serializers.ValidationError(
                "This email belongs to a deleted user. "
                "Please restore them from the users list instead."
            )
        raise serializers.ValidationError(
            "A user with this email already exists."
        )
    return value

def validate_roles(self, value):
        if not value:
            raise serializers.ValidationError("At least one role must be assigned.")
        return value
