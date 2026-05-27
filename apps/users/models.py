from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.users.managers import UserManager


class User(AbstractUser):
    """
    Кастомный пользователь системы.

    Роли:
      - admin: суперпользователь, заводится вручную (email + пароль),
        username приравнивается к email при создании через API.
      - commission_member / voter: создаются Мастермайндом через провижининг
        (имя + фамилия → username вида `ivan_ivanov_734`), email опционален.

    Логин в API (`login`) принимает и username, и email — за это отвечает
    EmailOrUsernameModelBackend.
    """

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        COMMISSION_MEMBER = 'commission_member', 'Член комиссии'
        VOTER = 'voter', 'Голосующий'

    email = models.EmailField('Email', blank=True, null=True, unique=True)
    role = models.CharField(
        'Роль',
        max_length=20,
        choices=Role.choices,
        default=Role.VOTER,
    )
    faculty_id = models.PositiveIntegerField(
        'ID факультета',
        null=True,
        blank=True,
        help_text='ForeignKey на university.Faculty подключим позже.',
    )
    is_temporary_password = models.BooleanField(
        'Временный пароль',
        default=True,
        help_text='True, пока пользователь не сменил одноразовый пароль.',
    )

    objects = UserManager()

    # USERNAME_FIELD = 'username' (наследуется из AbstractUser).
    # Email обязателен только для админа — это проверяется в UserManager
    # и StaffAdminCreateSerializer, а не на уровне модели.
    REQUIRED_FIELDS = ['email']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['username']

    def __str__(self) -> str:
        return self.username
