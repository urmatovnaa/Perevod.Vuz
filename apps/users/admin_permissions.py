from django.contrib.auth import get_user_model
from unfold.admin import ModelAdmin

User = get_user_model()


def is_commission_member(request) -> bool:
    user = request.user
    return (
        user.is_authenticated
        and user.is_staff
        and not user.is_superuser
        and getattr(user, 'role', None) == User.Role.COMMISSION_MEMBER
    )


def is_protected_admin_account(user) -> bool:
    return bool(
        user
        and (user.is_superuser or getattr(user, 'role', None) == User.Role.ADMIN)
    )


class CommissionMemberModelAdmin(ModelAdmin):
    """Полный доступ для commission_member к моделям своего приложения."""

    def _commission_member_has_access(self, request) -> bool:
        return is_commission_member(request)

    def has_module_permission(self, request):
        if self._commission_member_has_access(request):
            return True
        return super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        if self._commission_member_has_access(request):
            return True
        return super().has_view_permission(request, obj=obj)

    def has_add_permission(self, request):
        if self._commission_member_has_access(request):
            return True
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if self._commission_member_has_access(request):
            return True
        return super().has_change_permission(request, obj=obj)

    def has_delete_permission(self, request, obj=None):
        if self._commission_member_has_access(request):
            return True
        return super().has_delete_permission(request, obj=obj)


class CommissionMemberReadOnlyModelAdmin(CommissionMemberModelAdmin):
    """Commission_member может только просматривать."""

    def has_add_permission(self, request):
        if is_commission_member(request):
            return False
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if is_commission_member(request):
            return False
        return super().has_change_permission(request, obj=obj)

    def has_delete_permission(self, request, obj=None):
        if is_commission_member(request):
            return False
        return super().has_delete_permission(request, obj=obj)
