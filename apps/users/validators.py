"""
Валидация согласованности User.role и профилей OneToOne.
"""

from django.core.exceptions import ObjectDoesNotExist, ValidationError

from apps.users.models.role import Role

# Какой related_name профиля соответствует роли
ROLE_TO_PROFILE = {
    Role.Code.VOTER: 'voter_profile',
    Role.Code.COMMISSION_MEMBER: 'commission_profile',
    Role.Code.ADMIN: 'admin_profile',
}

ALL_PROFILE_ATTRS = tuple(ROLE_TO_PROFILE.values())


def _profile_exists(user, attr: str) -> bool:
    try:
        getattr(user, attr)
        return True
    except ObjectDoesNotExist:
        return False


def validate_user_role_profiles(user) -> None:
    """
    У одного пользователя не может быть профилей «чужих» ролей.
    Наличие «своего» профиля при создании не требуем — его добавляет manager после save.
    """
    if not user.role_id:
        raise ValidationError({'role': 'Роль обязательна.'})

    code = user.role.code
    expected_attr = ROLE_TO_PROFILE.get(code)
    if expected_attr is None:
        raise ValidationError({'role': f'Неизвестный код роли: {code}.'})

    errors = []
    for attr in ALL_PROFILE_ATTRS:
        if attr == expected_attr:
            continue
        if _profile_exists(user, attr):
            label = attr.replace('_', ' ')
            errors.append(
                ValidationError(
                    f'Для роли «{user.role.name}» недопустим профиль {label}.',
                    code='conflicting_profile',
                )
            )

    if errors:
        raise ValidationError(errors)
