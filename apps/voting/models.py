from django.db import models
from django.conf import settings


class SessionStatus(models.Model):
    """Статус сессии голосования."""
    
    class Meta:
        verbose_name = 'Статус сессии'
        verbose_name_plural = 'Статусы сессий'
        ordering = ['name']
    
    name = models.CharField(
        'Название',
        max_length=100,
        unique=True,
    )
    
    def __str__(self) -> str:
        return self.name


class VotingSession(models.Model):
    """Сессия голосования."""
    
    class Meta:
        verbose_name = 'Сессия голосования'
        verbose_name_plural = 'Сессии голосования'
        ordering = ['-date']
    
    date = models.DateField(
        'Дата',
    )
    status = models.ForeignKey(
        SessionStatus,
        on_delete=models.PROTECT,
        related_name='voting_sessions',
        verbose_name='Статус',
    )
    
    def __str__(self) -> str:
        return f"Сессия от {self.date} ({self.status.name})"


class VotingMember(models.Model):
    """Связь между сессией голосования и пользователями (члены комиссии)."""
    
    class Meta:
        verbose_name = 'Член комиссии'
        verbose_name_plural = 'Члены комиссии'
        unique_together = [['voting_session', 'user']]
        ordering = ['voting_session', 'user__username']
    
    voting_session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='voting_members',
        verbose_name='Сессия голосования',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='voting_memberships',
        verbose_name='Пользователь',
    )
    
    def __str__(self) -> str:
        return f"{self.user.username} - {self.voting_session}"


class Vote(models.Model):
    """Голос члена комиссии по заявке."""
    
    class Meta:
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'
        unique_together = [['application', 'user']]
        ordering = ['-application__reg_number', 'user__username']
    
    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Заявка',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Пользователь',
    )
    decision = models.BooleanField(
        'Решение',
        help_text='True - за, False - против',
    )
    
    def __str__(self) -> str:
        decision_text = 'За' if self.decision else 'Против'
        return f"Заявка #{self.application.reg_number}: {self.user.username} - {decision_text}"
