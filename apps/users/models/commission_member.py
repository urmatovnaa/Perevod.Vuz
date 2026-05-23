from django.db import models

from apps.users.models.role import Role
from apps.users.models.user import User


class CommissionMemberQuerySet(models.QuerySet):
    def with_profile(self):
        return self.select_related('role', 'commission_profile')


class CommissionMemberManager(models.Manager.from_queryset(CommissionMemberQuerySet)):
    def get_queryset(self):
        return super().get_queryset().filter(role__code=Role.Code.COMMISSION_MEMBER)


class CommissionMember(User):
    """
    Прокси-модель члена переводной комиссии.
    """

    objects = CommissionMemberManager()

    class Meta:
        proxy = True
        verbose_name = 'Член комиссии'
        verbose_name_plural = 'Члены комиссии'

    def save(self, *args, **kwargs):
        if self.pk is None and not self.role_id:
            self.role = Role.objects.get(code=Role.Code.COMMISSION_MEMBER)
        super().save(*args, **kwargs)
