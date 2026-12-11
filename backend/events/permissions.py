from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Allow access only to authenticated admins (is_staff, is_superuser, or role='admin')."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return (
            bool(user.is_staff)
            or bool(user.is_superuser)
            or getattr(user, "role", None) == "admin"
        )
