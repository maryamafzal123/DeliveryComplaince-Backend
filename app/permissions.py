from rest_framework.permissions import BasePermission

class RolePermission(BasePermission):
    allowed_roles = []  

    def has_permission(self, request, view):
        token_role = getattr(request.user, 'role', None)
        return token_role in self.allowed_roles