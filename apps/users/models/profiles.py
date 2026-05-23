from django.conf import settings
from django.db import models


class VoterProfile(models.Model):
    """Дополнительные поля голосующего (в т.ч. удалённое создание без участия пользователя)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='voter_profile',
        verbose_name='Пользователь',
    )
    is_provisioned = models.BooleanField(
        'Создан администратором',
        default=False,
        help_text='Учётная запись создана без участия голосующего (ФИО + одноразовый пароль).',
    )
    must_change_password = models.BooleanField(
        'Требуется смена пароля',
        default=False,
        help_text='После первого входа пользователь должен сменить пароль.',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='provisioned_voters',
        verbose_name='Создал',
    )
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)

    class Meta:
        verbose_name = 'Профиль голосующего'
        verbose_name_plural = 'Профили голосующих'

    def __str__(self) -> str:
        return f'Голосующий: {self.user}'


class CommissionMemberProfile(models.Model):
    """Дополнительные поля члена переводной комиссии."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='commission_profile',
        verbose_name='Пользователь',
    )
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)

    class Meta:
        verbose_name = 'Профиль члена комиссии'
        verbose_name_plural = 'Профили членов комиссии'

    def __str__(self) -> str:
        return f'Комиссия: {self.user}'


class AdminProfile(models.Model):
    """
    Профиль администратора (таблица users_adminprofile).

    Хранит всё, что относится к безопасности и аудиту, но не дублирует логин/пароль —
    они в User. См. также apps.users.models.administrator (описание архитектуры).

    Поля и зачем они нужны:
    - must_change_password: принудительная смена после выдачи временного пароля.
    - password_changed_at: дата последней смены (для будущей ротации, напр. раз в 90 дней).
    - failed_login_attempts / locked_until: защита от перебора (см. MAX_* ниже).
    - has_django_superuser_access: согласован с User.is_superuser; явная метка в UI/аудите.
    - created_by: кто создал учётку (другой админ); цепочка ответственности.
  """

    # Порог блокировки: после MAX_FAILED_LOGIN_ATTEMPTS неудачных входов — пауза LOCKOUT_MINUTES.
    MAX_FAILED_LOGIN_ATTEMPTS = 5
    LOCKOUT_MINUTES = 30

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='admin_profile',
        verbose_name='Пользователь',
    )
    must_change_password = models.BooleanField(
        'Требуется смена пароля',
        default=True,
        help_text='После первого входа или сброса пароля администратор должен задать новый пароль.',
    )
    password_changed_at = models.DateTimeField(
        'Пароль изменён',
        null=True,
        blank=True,
        help_text='Для политики ротации пароля в будущем.',
    )
    failed_login_attempts = models.PositiveSmallIntegerField(
        'Неудачных попыток входа',
        default=0,
    )
    locked_until = models.DateTimeField(
        'Заблокирован до',
        null=True,
        blank=True,
        help_text='Временная блокировка после перебора пароля.',
    )
    has_django_superuser_access = models.BooleanField(
        'Полный доступ Django (superuser)',
        default=False,
        help_text='Только для технического администратора. Не выдавать штатным операторам.',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='provisioned_admins',
        verbose_name='Создал',
    )
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)

    class Meta:
        verbose_name = 'Профиль администратора'
        verbose_name_plural = 'Профили администраторов'

    def __str__(self) -> str:
        return f'Администратор: {self.user}'

    @property
    def is_locked(self) -> bool:
        from django.utils import timezone

        return self.locked_until is not None and self.locked_until > timezone.now()

    def record_failed_login(self) -> None:
        from datetime import timedelta

        from django.utils import timezone

        self.failed_login_attempts += 1
        if self.failed_login_attempts >= self.MAX_FAILED_LOGIN_ATTEMPTS:
            self.locked_until = timezone.now() + timedelta(minutes=self.LOCKOUT_MINUTES)
        self.save(update_fields=['failed_login_attempts', 'locked_until', 'updated_at'])

    def reset_failed_logins(self) -> None:
        self.failed_login_attempts = 0
        self.locked_until = None
        self.save(update_fields=['failed_login_attempts', 'locked_until', 'updated_at'])

    def mark_password_changed(self) -> None:
        from django.utils import timezone

        self.must_change_password = False
        self.password_changed_at = timezone.now()
        self.save(update_fields=['must_change_password', 'password_changed_at', 'updated_at'])
