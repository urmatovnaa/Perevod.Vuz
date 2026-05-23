from django.db import models

from apps.users.models.role import Role
from apps.users.models.user import User


class VoterQuerySet(models.QuerySet):
    def with_profile(self):
        return self.select_related('role', 'voter_profile')


class VoterManager(models.Manager.from_queryset(VoterQuerySet)):
    def get_queryset(self):
        return super().get_queryset().filter(role__code=Role.Code.VOTER)


class Voter(User):
    """
    Прокси-модель голосующего: те же строки в БД, что у User,
    но отдельный API и queryset только для роли «голосующий».
    """

    objects = VoterManager()

    class Meta:
        proxy = True
        verbose_name = 'Голосующий'
        verbose_name_plural = 'Голосующие'

    def save(self, *args, **kwargs):
        if self.pk is None and not self.role_id:
            self.role = Role.objects.get(code=Role.Code.VOTER)
        super().save(*args, **kwargs)
