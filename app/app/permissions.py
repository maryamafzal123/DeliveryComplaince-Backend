from rest_framework.permissions import BasePermission

class RolePermission(BasePermission):
    allowed_roles = []

    def has_permission(self, request, view):
        if not request.auth:
            return False

        token_roles = request.auth.get('roles', [])
        return any(role in self.allowed_roles for role in token_roles)

    
class IsAdmin(RolePermission):
    allowed_roles = ['admin']

class IsFleet(RolePermission):
    allowed_roles = ['fleet']

class IsPepsi(RolePermission):
    allowed_roles = ['pepsi']

class IsFleetOrPepsi(RolePermission):
    allowed_roles = ['fleet', 'pepsi']