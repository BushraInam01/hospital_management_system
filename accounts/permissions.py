from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    """
    Base permission class for hospital user roles.
    """

    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role in self.allowed_roles
        )


class IsAdmin(RolePermission):
    allowed_roles = ("ADMIN",)


class IsDoctor(RolePermission):
    allowed_roles = ("DOCTOR",)


class IsPatient(RolePermission):
    allowed_roles = ("PATIENT",)


class IsReceptionist(RolePermission):
    allowed_roles = ("RECEPTIONIST",)


class IsAdminOrDoctor(RolePermission):
    allowed_roles = ("ADMIN", "DOCTOR")


class IsAdminOrReceptionist(RolePermission):
    allowed_roles = ("ADMIN", "RECEPTIONIST")
