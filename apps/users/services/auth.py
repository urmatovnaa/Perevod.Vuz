"""
Проверка учётных данных с учётом профилей безопасности.

Подключать из API login view вместо «голого» TokenObtainPairView,
когда понадобится единая точка входа для всех ролей.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth import authenticate
from apps.users.models import User


class AuthenticationFailedError(Exception):
    """Неверный логин или пароль."""


class AccountLockedError(Exception):
    """Временная блокировка после перебора пароля (AdminProfile)."""


class MustChangePasswordError(Exception):
    """
    Успешная проверка пароля, но требуется смена перед доступом к API.
    Вызывающий код может обработать отдельным endpoint смены пароля.
    """

    def __init__(self, user: User):
        self.user = user
        super().__init__('Требуется смена пароля.')


@dataclass(frozen=True)
class AuthResult:
    user: User
    must_change_password: bool


def _get_user_for_username(username: str) -> User | None:
    try:
        return User.objects.select_related('role').get(username=username)
    except User.DoesNotExist:
        return None


def _must_change_password(user: User) -> bool:
    if user.is_admin:
        profile = user.get_admin_profile()
        if profile and profile.must_change_password:
            return True
    if user.is_voter:
        profile = user.get_voter_profile()
        if profile and profile.must_change_password:
            return True
    return False


def _check_account_locked(user: User) -> None:
    if not user.is_admin:
        return
    profile = user.get_admin_profile()
    if profile and profile.is_locked:
        raise AccountLockedError('Учётная запись временно заблокирована.')


def _record_failed_login(user: User | None) -> None:
    if user is None or not user.is_admin:
        return
    profile = user.get_admin_profile()
    if profile:
        profile.record_failed_login()


def _reset_failed_logins(user: User) -> None:
    if not user.is_admin:
        return
    profile = user.get_admin_profile()
    if profile:
        profile.reset_failed_logins()


def authenticate_user(
    username: str,
    password: str,
    *,
    reject_if_must_change_password: bool = False,
) -> AuthResult:
    """
    Аутентификация с проверкой is_active, блокировки и флага смены пароля.

    :param reject_if_must_change_password: если True — бросает MustChangePasswordError
        вместо возврата AuthResult (для строгого API).
    """
    candidate = _get_user_for_username(username)
    if candidate is not None:
        _check_account_locked(candidate)

    user = authenticate(username=username, password=password)
    if user is None:
        _record_failed_login(candidate)
        raise AuthenticationFailedError('Неверный логин или пароль.')

    if not user.is_active:
        raise AuthenticationFailedError('Учётная запись отключена.')

    _reset_failed_logins(user)
    must_change = _must_change_password(user)

    if must_change and reject_if_must_change_password:
        raise MustChangePasswordError(user)

    return AuthResult(user=user, must_change_password=must_change)
