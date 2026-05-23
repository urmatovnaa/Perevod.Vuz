from __future__ import annotations

import secrets
import string
import uuid

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import transaction
from django.utils.text import slugify


def _generate_username(full_name: str) -> str:
    base = slugify(full_name, allow_unicode=True).replace('-', '_') or 'user'
    suffix = uuid.uuid4().hex[:6]
    return f'{base}_{suffix}'[:150]


def _generate_temporary_password(length: int = 12) -> str:
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


class UserManager(DjangoUserManager):
    def _get_role(self, code: str):
        from apps.users.models.role import Role

        return Role.objects.get(code=code)

    def create_user(
        self,
        username: str,
        password: str | None = None,
        *,
        full_name: str = '',
        role: str | None = None,
        **extra_fields,
    ):
        if not username:
            raise ValueError('Логин обязателен.')
        if not full_name:
            raise ValueError('ФИО обязательно.')

        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)

        role_code = role or extra_fields.pop('role_code', None)
        if role_code is None:
            raise ValueError('Роль обязательна для обычного пользователя.')

        role_obj = self._get_role(role_code)
        user = self.model(
            username=username,
            full_name=full_name,
            role=role_obj,
            **extra_fields,
        )
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        username: str,
        password: str | None = None,
        *,
        full_name: str = 'Администратор',
        **extra_fields,
    ):
        """
        Технический администратор (manage.py createsuperuser).

        User: role=admin, is_staff=True, is_superuser=True.
        AdminProfile: has_django_superuser_access=True, must_change_password=False.

        Использовать только для первичного развёртывания и break-glass.
        Штатных операторов создавать через create_admin() без superuser.
        """
        from apps.users.models.role import Role

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')

        user = self.create_user(
            username,
            password,
            full_name=full_name,
            role=Role.Code.ADMIN,
            **extra_fields,
        )
        from apps.users.models.profiles import AdminProfile

        AdminProfile.objects.create(
            user=user,
            must_change_password=False,
            has_django_superuser_access=True,
        )
        return user

    @transaction.atomic
    def create_admin(
        self,
        full_name: str,
        *,
        username: str | None = None,
        password: str | None = None,
        email: str = '',
        must_change_password: bool = True,
        grant_superuser_access: bool = False,
        created_by=None,
    ) -> tuple:
        """
        Штатный администратор системы перевода.

        User:
          - role=admin, is_staff=True
          - is_superuser=False (по умолчанию) — нет полного обхода прав Django
        AdminProfile:
          - must_change_password: по умолчанию True (временный пароль при создании)
          - has_django_superuser_access: True только если grant_superuser_access=True

        grant_superuser_access=True — только с явным password= (не автогенерация).
        Возвращает (user, plain_password) — пароль показать создателю один раз.

        Пример:
          user, pwd = User.objects.create_admin(
              'Иванова М.П.',
              email='m.ivanova@university.local',
              created_by=request.user,
          )
        """
        from apps.users.models.profiles import AdminProfile
        from apps.users.models.role import Role

        if grant_superuser_access and not password:
            raise ValueError(
                'Для учётной записи с superuser нужен явный надёжный пароль, не автогенерация.',
            )

        username = username or _generate_username(full_name)
        plain_password = password or _generate_temporary_password()

        user = self.create_user(
            username=username,
            password=plain_password,
            full_name=full_name,
            role=Role.Code.ADMIN,
            email=email,
            is_staff=True,
            is_superuser=grant_superuser_access,
        )
        AdminProfile.objects.create(
            user=user,
            must_change_password=must_change_password,
            has_django_superuser_access=grant_superuser_access,
            created_by=created_by,
        )
        return user, plain_password

    @transaction.atomic
    def create_voter(
        self,
        full_name: str,
        *,
        username: str | None = None,
        password: str | None = None,
        provisioned: bool = False,
        created_by=None,
    ) -> tuple:
        """
        Создаёт голосующего. При provisioned=True выдаётся одноразовый пароль,
        после первого входа потребуется смена (must_change_password).
        Возвращает (user, plain_password).
        """
        from apps.users.models.profiles import VoterProfile
        from apps.users.models.role import Role

        username = username or _generate_username(full_name)
        plain_password = password or _generate_temporary_password()

        user = self.create_user(
            username=username,
            password=plain_password,
            full_name=full_name,
            role=Role.Code.VOTER,
        )
        VoterProfile.objects.create(
            user=user,
            is_provisioned=provisioned,
            must_change_password=provisioned,
            created_by=created_by,
        )
        return user, plain_password

    @transaction.atomic
    def create_commission_member(
        self,
        full_name: str,
        *,
        username: str | None = None,
        password: str | None = None,
    ) -> tuple:
        from apps.users.models.profiles import CommissionMemberProfile
        from apps.users.models.role import Role

        username = username or _generate_username(full_name)
        plain_password = password or _generate_temporary_password()

        user = self.create_user(
            username=username,
            password=plain_password,
            full_name=full_name,
            role=Role.Code.COMMISSION_MEMBER,
        )
        CommissionMemberProfile.objects.create(user=user)
        return user, plain_password
