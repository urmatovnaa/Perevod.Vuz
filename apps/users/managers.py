from django.contrib.auth.models import BaseUserManager
from django.db import transaction

from apps.users.services.credentials import (
    generate_username,
    make_random_password,
)


class UserManager(BaseUserManager):
    """
    Менеджер пользователя.

    Все обращения к модели идут через `self.model`, чтобы менеджер не
    зависел от конкретного класса `apps.users.models.User` и переживал
    подмену через `settings.AUTH_USER_MODEL`.
    """

    use_in_migrations = True

    def _create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('Username обязателен.')
        email = self.normalize_email(email) if email else None
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('role', self.model.Role.VOTER)
        return self._create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', self.model.Role.ADMIN)
        extra_fields.setdefault('is_temporary_password', False)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')
        if not email:
            raise ValueError('Email обязателен для суперпользователя.')

        return self._create_user(username, email, password, **extra_fields)

    @transaction.atomic
    def create_admin(self, email: str, password: str, **extra_fields):
        """
        Создание админа: вводятся только email и пароль.
        Username приравнивается к email — чтобы и `login=<email>`, и
        `login=<username>` через EmailOrUsernameModelBackend срабатывали.
        """
        if not email:
            raise ValueError('Email обязателен для админа.')
        email = email.strip().lower()
        if self.filter(email__iexact=email).exists():
            raise ValueError('Пользователь с таким email уже существует.')
        if self.filter(username__iexact=email).exists():
            raise ValueError('Пользователь с таким логином уже существует.')

        extra_fields.setdefault('role', self.model.Role.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_temporary_password', False)

        return self._create_user(
            username=email,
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
        Создание пользователя Мастермайндом: имя + фамилия + роль
        (только commission_member и voter).

        Генерируется постоянный username формата `ivan_ivanov_734`,
        одноразовый пароль. Email — опционален и привязывается позже
        через `/api/users/me/` или `/api/users/complete-registration/`.

        Возвращает (user, username, plain_password).
        """
        allowed_roles = {
            self.model.Role.COMMISSION_MEMBER,
            self.model.Role.VOTER,
        }
        if role not in allowed_roles:
            raise ValueError(
                'Провижининг доступен только для ролей commission_member и voter.',
            )

        username = generate_username(
            first_name,
            last_name,
            user_model=self.model,
        )
        plain_password = make_random_password(length=10)

        # is_staff не передаём явно: User.save() выставит его из роли —
        # commission_member получит True, voter — False.
        user = self._create_user(
            username=username,
            email=None,
            password=plain_password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            faculty_id=faculty_id,
            is_superuser=False,
            is_temporary_password=True,
        )
        return user, username, plain_password
