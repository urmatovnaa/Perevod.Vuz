from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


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
    
    # Связь с голосующими через промежуточную таблицу VotingMember
    voters = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='VotingMember',
        related_name='voting_sessions',
        verbose_name='Голосующие',
        blank=True,
    )
    
    def __str__(self) -> str:
        return f"Сессия от {self.date} ({self.status.name})"

    def get_total_voters_count(self):
        """Общее количество голосующих в сессии."""
        return self.voters.count()

    def get_collected_votes_count(self, application):
        """Количество собранных голосов по конкретному заявлению."""
        return Vote.objects.filter(
            session=self,
            application=application
        ).count()

    def is_voting_completed_for_application(self, application):
        """Проверка, проголосовали ли все по заявлению."""
        total = self.get_total_voters_count()
        if total == 0:
            return False
        return self.get_collected_votes_count(application) == total

    def calculate_result_for_application(self, application):
        """
        Подсчет результатов по заявлению.
        Возвращает (accepted: bool, votes_for: int, votes_against: int)
        """
        votes = Vote.objects.filter(session=self, application=application)
        votes_for = votes.filter(decision=True).count()
        votes_against = votes.filter(decision=False).count()
        total = votes_for + votes_against
        
        if total == 0:
            return None, 0, 0
        
        accepted = votes_for > votes_against
        return accepted, votes_for, votes_against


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
    
    session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Сессия голосования',
        null=True, #заглушка
        blank=True
    )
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

    def clean(self):
        """Валидация: голосующий должен быть в списке участников сессии."""
        if not self.session.voters.filter(id=self.user.id).exists():
            raise ValidationError(
                f'Голосующий {self.user.username} не включен в сессию'
            )
        
        # Проверяем, что заявление есть в сессии (поле voting_session у заявки)
        if self.application.voting_session != self.session:
            raise ValidationError(
                f'Заявление {self.application.reg_number} не включено в эту сессию'
            )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)