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
    
    status = models.ForeignKey(
        SessionStatus,
        on_delete=models.PROTECT,
        related_name='voting_sessions',
        verbose_name='Статус',
    )

    protocol_number = models.CharField(
        'Номер протокола',
        max_length=50,
        unique=True,
        blank=True,
    )
    date = models.DateField(
        'Дата заседания',
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    # ДОБАВЛЯЕМ: связь с заявлениями через промежуточную таблицу
    applications = models.ManyToManyField(
        'applications.Application',
        through='SessionApplication',
        related_name='voting_sessions_through',
        verbose_name='Заявления на рассмотрении',
        blank=True,
    )
    
    # ДОБАВЛЯЕМ: связь с голосующими через промежуточную таблицу
    voters = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='SessionVoter',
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

#
class SessionApplication(models.Model):
    """
    Промежуточная таблица: заявления в сессии.
    """
    
    class Meta:
        verbose_name = 'Заявление в сессии'
        verbose_name_plural = 'Заявления в сессиях'
        unique_together = [['session', 'application']]
        ordering = ['session', 'application__reg_number']
    
    session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='session_applications',
        verbose_name='Сессия',
    )
    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.CASCADE,
        related_name='session_applications',
        verbose_name='Заявление',
    )
    
    
    def __str__(self) -> str:
        return f"{self.application.reg_number} в сессии {self.session.date}"
    

class SessionVoter(models.Model):
    """
    Промежуточная таблица: голосующие в сессии.
    """
    
    class Meta:
        verbose_name = 'Голосующий в сессии'
        verbose_name_plural = 'Голосующие в сессиях'
        unique_together = [['session', 'user']]
        ordering = ['session', 'user__username']
    
    session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='session_voters',
        verbose_name='Сессия',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='session_voters',
        verbose_name='Голосующий',
        limit_choices_to={'role__in': ['voter', 'admin']},
    )
    
    def __str__(self) -> str:
        return f"{self.user.username} в сессии {self.session.date}"



class Vote(models.Model):
    """Голос члена комиссии по заявке."""
    
    class Meta:
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'
<<<<<<< Updated upstream
        unique_together = [['application_number', 'user']]
        ordering = ['-application_number', 'user__username']
    
    application_number = models.IntegerField(
        'Номер заявки',
=======
        unique_together = [['session', 'application', 'user']]
        ordering = ['-application__reg_number', 'user__username']

    session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Сессия',
    )
    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Заявка',
>>>>>>> Stashed changes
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
    created_at = models.DateTimeField('Дата голоса', auto_now_add=True)
    
    def __str__(self) -> str:
        decision_text = 'За' if self.decision else 'Против'
<<<<<<< Updated upstream
        return f"Заявка #{self.application_number}: {self.user.username} - {decision_text}"
=======
        return f"Заявка #{self.application.reg_number}: {self.user.username} - {decision_text}"

    def clean(self):
        """Валидация: голосующий должен быть в списке участников сессии."""
        if not self.session.voters.filter(id=self.user.id).exists():
            raise ValidationError(
                f'Голосующий {self.user.username} не включен в сессию'
            )
        
        # Проверяем, что заявление есть в сессии
        if not self.session.applications.filter(id=self.application.id).exists():
            raise ValidationError(
                f'Заявление {self.application.reg_number} не включено в сессию'
            )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
>>>>>>> Stashed changes
