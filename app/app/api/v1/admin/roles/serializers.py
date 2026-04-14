from django.contrib.auth.models import Group
from rest_framework import serializers


class AdminRoleSerializer(serializers.ModelSerializer):
    """Used for list and detail."""

    class Meta:
        model = Group
        fields = ['id', 'name']
        read_only_fields = ['id']


class AdminRoleCreateSerializer(serializers.ModelSerializer):
    """Used when admin creates a new role."""

    class Meta:
        model = Group
        fields = ['name']

    def validate_name(self, value):
        value = value.strip().lower()
        if Group.objects.filter(name=value).exists():
            raise serializers.ValidationError("A role with this name already exists.")
        return value


class AdminRoleUpdateSerializer(serializers.ModelSerializer):
    """Used when admin updates a role."""

    class Meta:
        model = Group
        fields = ['name']

    def validate_name(self, value):
        value = value.strip().lower()
        qs = Group.objects.filter(name=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A role with this name already exists.")
        return value
