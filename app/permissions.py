from rest_framework.permissions import BasePermission

class RolePermission(BasePermission):
    allowed_roles = []

    def has_permission(self, request, view):
        if not request.auth:
            return False

        token_role = request.auth.get('role')
        return token_role in self.allowed_roles