from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.users.managers import UserManager


class User(AbstractUser):
    """Кастомный пользователь: роль (choices) и опциональный ID факультета."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        SECRETARY = 'secretary', 'Секретарь'
        DIRECTOR = 'director', 'Директор'
        MASTERMIND = 'mastermind', 'Мастермайнд'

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

    objects = UserManager()

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['username']

    def __str__(self) -> str:
        return self.get_username()
