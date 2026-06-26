from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


def validate_password_change(
    user,
    *,
    new_password: str,
    new_password_confirm: str,
    old_password: str | None = None,
    require_current_password: bool | None = None,
) -> None:
    """
    Проверяет данные смены пароля без сохранения в БД.

    require_current_password:
      * None — требовать старый пароль, если у пользователя не временный пароль;
      * True / False — явное переопределение (staff-смена чужого пароля → False).
    """
    if require_current_password is None:
        require_current_password = not user.is_temporary_password

    errors: dict[str, list[str]] = {}

    if new_password != new_password_confirm:
        errors['new_password_confirm'] = ['Пароли не совпадают.']

    if require_current_password:
        if not old_password:
            errors['old_password'] = ['Укажите текущий пароль.']
        elif not user.check_password(old_password):
            errors['old_password'] = ['Неверный текущий пароль.']

    if errors:
        raise ValidationError(errors)

    validate_password(new_password, user)


def change_user_password(
    user,
    *,
    new_password: str,
    new_password_confirm: str,
    old_password: str | None = None,
    require_current_password: bool | None = None,
    extra_update_fields: list[str] | None = None,
):
    """Единая смена пароля для API и Django admin."""
    validate_password_change(
        user,
        new_password=new_password,
        new_password_confirm=new_password_confirm,
        old_password=old_password,
        require_current_password=require_current_password,
    )
    user.change_password(new_password, extra_update_fields=extra_update_fields)
    return user
