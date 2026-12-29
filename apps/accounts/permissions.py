from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.role == "admin")


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user)


class AdminOrReadOnly(BasePermission):  # padhna sabko, badalna sirf admin
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_admin(request.user)
