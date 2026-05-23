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
