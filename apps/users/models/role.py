from django.db import models


class Role(models.Model):
    """Таблица «Роль» — тип учётной записи в системе."""

    class Code(models.TextChoices):
        VOTER = 'voter', 'Голосующий'
        COMMISSION_MEMBER = 'commission_member', 'Член переводной комиссии'
        ADMIN = 'admin', 'Администратор'

    code = models.CharField(
        'Код',
        max_length=32,
        choices=Code.choices,
        unique=True,
    )
    name = models.CharField('Название', max_length=100)

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name
