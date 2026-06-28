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

    # Роли, которым полагается доступ в Django-admin (is_staff=True).
    # Изменения этого множества синхронизируются с БД через save().
    STAFF_ROLES = frozenset({Role.ADMIN, Role.COMMISSION_MEMBER})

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

    def change_password(self, raw_password, *, commit=True, extra_update_fields=None):
        """
        Смена пароля пользователем или администратором.

        Если is_temporary_password == True → сбрасываем в False:
        пользователь больше не на одноразовом пароле.
        """
        self.set_password(raw_password)
        update_fields = ['password']
        if self.is_temporary_password:
            self.is_temporary_password = False
            update_fields.append('is_temporary_password')
        if extra_update_fields:
            update_fields.extend(
                field for field in extra_update_fields if field not in update_fields
            )
        if commit:
            self.save(update_fields=update_fields)
        return self

    def set_temporary_password(self, raw_password, *, commit=True):
        """
        Выдать новый одноразовый пароль (кнопка/ action в admin).
        Явно ставим is_temporary_password = True.
        """
        self.set_password(raw_password)
        self.is_temporary_password = True
        if commit:
            self.save(update_fields=['password', 'is_temporary_password'])
        return self

    def save(self, *args, **kwargs):
        """
        Синхронизируем `is_staff` с ролью: admin и член комиссии получают
        доступ в админку, voter — нет. Так невозможно случайно создать
        члена комиссии без is_staff (например, через shell или REST).

        Если save() вызывается с явным update_fields и роль среди них —
        дополним список флагом is_staff, чтобы изменение записалось.
        Если update_fields передан, но роли в нём нет, в is_staff не
        лезем — это позволяет точечно обновлять password/last_login и т.п.
        """
        update_fields = kwargs.get('update_fields')
        if update_fields is None or 'role' in update_fields:
            desired_is_staff = self.role in self.STAFF_ROLES
            if self.role == self.Role.VOTER:
                self.is_staff = False
            elif desired_is_staff:
                self.is_staff = True
            if update_fields is not None and 'role' in update_fields:
                kwargs['update_fields'] = list({*update_fields, 'is_staff'})
        super().save(*args, **kwargs)
