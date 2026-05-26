from django.contrib.auth.models import BaseUserManager
from django.db import transaction

from apps.users.services.credentials import (
    generate_temporary_email,
    generate_username,
    generate_username_from_email,
    make_random_password,
)


class UserManager(BaseUserManager):
    """Менеджер пользователя с email как основным логином."""

    use_in_migrations = True

    def _create_user(self, email, username, password, **extra_fields):
        if not email:
            raise ValueError('Email обязателен.')
        if not username:
            raise ValueError('Username обязателен.')
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, username=None, password=None, **extra_fields):
        from apps.users.models import User

        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('role', User.Role.DIRECTOR)
        if not username:
            username = generate_username_from_email(email)
        return self._create_user(email, username, password, **extra_fields)

    def create_superuser(self, email, username=None, password=None, **extra_fields):
        from apps.users.models import User

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_temporary_password', False)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')

        if not username:
            username = generate_username_from_email(email)
        return self._create_user(email, username, password, **extra_fields)

    @transaction.atomic
    def create_admin(self, email: str, password: str, **extra_fields):
        """Совместимый с прежним API алиас: создаёт superuser-админа по email."""
        from apps.users.models import User

        email = email.strip().lower()
        if self.filter(email__iexact=email).exists():
            raise ValueError('Пользователь с таким email уже существует.')

        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_temporary_password', False)

        return self.create_user(
            email=email,
            password=password,
            **extra_fields,
        )

    @transaction.atomic
    def create_provisioned_user(
        self,
        first_name: str,
        last_name: str,
        role: str,
        *,
        faculty_id: int | None = None,
    ) -> tuple:
        """
        Создание пользователя Мастермайндом: только имя, фамилия и роль.
        Сама генерируется username (транслит), временный email
        (`<username>@temporary.bfu.ru`) и одноразовый пароль.
        Возвращает (user, username, plain_password).
        """
        from apps.users.models import User

        # Все значения должны существовать в User.Role.choices, иначе БД
        # выбросит ошибку валидации при сохранении строки. Если добавляешь
        # сюда новую роль — добавь её и в User.Role.
        allowed_roles = {
            User.Role.COMMISSION_MEMBER,
            User.Role.VOTER,
            User.Role.SECRETARY,
            User.Role.DIRECTOR,
            User.Role.MASTERMIND,
        }
        if role not in allowed_roles:
            raise ValueError('Эту роль нельзя создавать через провижининг.')

        username = generate_username(first_name, last_name)
        temporary_email = generate_temporary_email(username)
        plain_password = make_random_password(length=10)

        user = self._create_user(
            email=temporary_email,
            username=username,
            password=plain_password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            faculty_id=faculty_id,
            is_staff=False,
            is_superuser=False,
            is_temporary_password=True,
        )
        return user, username, plain_password
