from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models

from apps.users.managers import UserManager
from apps.users.validators import validate_user_role_profiles


class User(AbstractUser):
    """
    Таблица «Пользователь» — общая учётная запись (логин, пароль, ФИО, роль).
    Конкретный тип (голосующий / комиссия) задаётся ролью и профилем OneToOne.
    """

    full_name = models.CharField('ФИО', max_length=255)
    role = models.ForeignKey(
        'users.Role',
        on_delete=models.PROTECT,
        related_name='users',
        verbose_name='Роль',
    )

    first_name = None
    last_name = None
    email = models.EmailField('Email', blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['full_name', 'username']

    def __str__(self) -> str:
        return self.full_name or self.username

    def clean(self):
        super().clean()
        validate_user_role_profiles(self)

    @property
    def is_voter(self) -> bool:
        from apps.users.models.role import Role

        return self.role.code == Role.Code.VOTER

    @property
    def is_commission_member(self) -> bool:
        from apps.users.models.role import Role

        return self.role.code == Role.Code.COMMISSION_MEMBER

    @property
    def is_admin(self) -> bool:
        from apps.users.models.role import Role

        return self.role.code == Role.Code.ADMIN

    def get_voter_profile(self):
        if hasattr(self, 'voter_profile'):
            return self.voter_profile
        return None

    def get_commission_profile(self):
        if hasattr(self, 'commission_profile'):
            return self.commission_profile
        return None

    def get_admin_profile(self):
        if hasattr(self, 'admin_profile'):
            return self.admin_profile
        return None
