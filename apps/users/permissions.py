from rest_framework.permissions import BasePermission


class IsSuperUser(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_superuser)


class IsRegistrationCompleted(BasePermission):
    """
    Аутентифицированный пользователь с is_temporary_password=False.

    Используется как глобальный DEFAULT_PERMISSION_CLASSES: пользователь
    с временным паролем НЕ может ходить ни в один защищённый эндпоинт,
    пока не пройдёт `/api/users/complete-registration/`. Сам этот
    эндпоинт и `/api/auth/change-password/` явно ставят `IsAuthenticated`
    и переопределяют дефолт.
    """

    message = (
        'Сначала завершите регистрацию: смените временный пароль '
        'через /api/users/complete-registration/.'
    )

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return not getattr(user, 'is_temporary_password', False)
