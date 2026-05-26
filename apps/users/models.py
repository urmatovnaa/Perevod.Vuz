from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.users.managers import UserManager


class User(AbstractUser):
    """
    Кастомный пользователь.

    Авторизация — по email (USERNAME_FIELD = 'email').
    `username` — технический логин, который генерируется при создании
    пользователя Мастермайндом (или из локальной части email для админа).
    `is_temporary_password` снимается после `complete-registration`,
    когда пользователь сам задаёт реальный email и постоянный пароль.
    """

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        SECRETARY = 'secretary', 'Секретарь'
        DIRECTOR = 'director', 'Директор'
        MASTERMIND = 'mastermind', 'Мастермайнд'
        COMMISSION_MEMBER = 'commission_member', 'Член комиссии'
        VOTER = 'voter', 'Голосующий'

    email = models.EmailField('Email', blank=True, unique=True)
    role = models.CharField(
        'Роль',
        max_length=20,
        choices=Role.choices,
        default=Role.DIRECTOR,
    )
    faculty_id = models.PositiveIntegerField(
        'ID факультета',
        null=True,
        blank=True,
        help_text='Для закрепления директора за факультетом (связь с моделью факультета — позже).',
    )
    is_temporary_password = models.BooleanField(
        'Временный пароль',
        default=True,
        help_text='True, пока пользователь не сменил одноразовый пароль и не привязал реальный email.',
    )

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['username']

    def __str__(self) -> str:
        return self.email or self.username

    @property
    def has_real_email(self) -> bool:
        from apps.users.services.credentials import TEMPORARY_EMAIL_DOMAIN

        return bool(self.email) and not self.email.endswith(f'@{TEMPORARY_EMAIL_DOMAIN}')
