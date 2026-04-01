from rest_framework import serializers


class AdminDashboardStatsSerializer(serializers.Serializer):
    """Replicates PHP DashboardController: Traccar devices + groups + DB counts."""
    devices = serializers.ListField(child=serializers.DictField(), default=list)
    groups = serializers.ListField(child=serializers.DictField(), default=list)
    total_users = serializers.IntegerField()
    total_vehicles = serializers.IntegerField()
    total_roles = serializers.IntegerField()
    total_deliveries = serializers.IntegerField()
    total_dispatches = serializers.IntegerField()
