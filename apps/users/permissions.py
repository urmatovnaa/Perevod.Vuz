"""
DRF-права по ролям пользователя.

Использование во view:
    permission_classes = [IsAuthenticated, IsCommissionMember]
"""

from rest_framework.permissions import BasePermission

from apps.users.models.role import Role


class _RolePermission(BasePermission):
    """Базовый класс: доступ только при совпадении role.code."""

    role_code: str = ''

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if not hasattr(user, 'role'):
            return False
        return user.role.code == self.role_code


class IsVoter(_RolePermission):
    """Голосование: только пользователи с ролью «голосующий»."""

    role_code = Role.Code.VOTER


class IsCommissionMember(_RolePermission):
    """Переводная комиссия: ввод и редактирование заявок."""

    role_code = Role.Code.COMMISSION_MEMBER


class IsAdministrator(_RolePermission):
    """Администрирование системы (роль admin, без обязательного is_superuser)."""

    role_code = Role.Code.ADMIN


class IsStaffAdministrator(BasePermission):
    """
    Админ с доступом в Django Admin (is_staff).
    Для break-glass — дополнительно is_superuser на view.
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        return (
            user
            and user.is_authenticated
            and user.is_admin
            and user.is_staff
        )
