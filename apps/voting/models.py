from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Count, Q

from apps.applications.models import Application
from apps.university.models import Potok


class VotingSession(models.Model):
    """Сессия голосования."""

    class Status(models.TextChoices):
        CREATED = 'created', 'Создана'
        IN_PROGRESS = 'in_progress', 'Идёт'
        COMPLETED = 'completed', 'Завершена'

    class Meta:
        verbose_name = 'Сессия голосования'
        verbose_name_plural = 'Сессии голосования'
        ordering = ['-date']
    
    date = models.DateField(
        'Дата',
    )
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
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
        return f"Сессия от {self.date} ({self.get_status_display()})"

    def get_total_voters_count(self):
        """Общее количество голосующих в сессии."""
        return self.voters.count()

    def get_collected_votes_count(self, application):
        """Количество собранных голосов по конкретному заявлению."""
        return self.votes.filter(application=application).count()

    def is_voting_completed_for_application(self, application):
        """Проверка, проголосовали ли все по заявлению."""
        total = self.get_total_voters_count()
        if total == 0:
            return False
        # Оптимизировано: прямой запрос через менеджер связи
        return self.votes.filter(application=application).count() == total

    def calculate_result_for_application(self, application):
        """
        Высокоэффективный подсчет результатов по заявлению за ОДИН запрос к БД.
        Возвращает (accepted: bool, votes_for: int, votes_against: int)
        """
        result = self.votes.filter(application=application).aggregate(
            v_for=Count('id', filter=Q(decision=True)),
            v_against=Count('id', filter=Q(decision=False))
        )
        
        votes_for = result['v_for'] or 0
        votes_against = result['v_against'] or 0
        total = votes_for + votes_against

        if total == 0:
            return None, 0, 0

        accepted = votes_for > votes_against
        return accepted, votes_for, votes_against
    
    def is_voting_completed(self):
        """Проверяет, завершено ли голосование по всем заявлениям."""
        total_voters = self.get_total_voters_count()
        if total_voters == 0:
            return False
        
        applications_count = self.session_applications.count()
        if applications_count == 0:
            return False
            
        total_votes_needed = applications_count * total_voters
        return self.votes.count() >= total_votes_needed
    
    def can_be_completed(self) -> tuple[bool, list[str]]:
        """
        Проверяет, можно ли завершить сессию.
        ОПТИМИЗИРОВАНО: Выполняет 1 запрос к заявкам вместо N+1 в цикле.
        """
        errors = []
        total_voters = self.get_total_voters_count()
        
        if total_voters == 0:
            errors.append("В сессии нет голосующих")
            return False, errors
        
        apps_with_votes = self.session_applications.annotate(
            collected_votes_count=Count('votes', filter=Q(votes__session=self))
        )
        
        if not apps_with_votes.exists():
            errors.append("В сессии нет заявлений")
            return False, errors
        
        for application in apps_with_votes:
            if application.collected_votes_count < total_voters:
                errors.append(
                    f"По заявлению {application.reg_number} проголосовало "
                    f"{application.collected_votes_count} из {total_voters} голосующих"
                )
        
        return len(errors) == 0, errors


class SessionVacancy(models.Model):
    """Вакантные места, выделенные ректором под конкретную сессию."""
    voting_session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='vacancies',
        verbose_name='Сессия голосования'
    )
    potok = models.ForeignKey(
        Potok,
        on_delete=models.PROTECT,
        related_name='session_vacancies',
        verbose_name='Поток'
    )
    budget_places = models.PositiveIntegerField('Бюджетных мест', default=0)
    paid_places = models.PositiveIntegerField('Платных мест', default=0)

    class Meta:
        verbose_name = 'Вакантное место сессии'
        verbose_name_plural = 'Вакантные места сессии'
        constraints = [
            models.UniqueConstraint(
                fields=['voting_session', 'potok'], 
                name='unique_session_potok_vacancy'
            )
        ]

    def clean(self):
        """Валидация: нельзя выделить больше мест, чем есть в потоке."""
        if self.potok:
            if self.budget_places > self.potok.budget_places:
                raise ValidationError(
                    f'Бюджетных мест ({self.budget_places}) больше, чем в потоке ({self.potok.budget_places})'
                )
            if self.paid_places > self.potok.paid_places:
                raise ValidationError(
                    f'Платных мест ({self.paid_places}) больше, чем в потоке ({self.potok.paid_places})'
                )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.potok.name} на сессии {self.voting_session.date}'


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
        on_delete=models.PROTECT,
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
        unique_together = [['session', 'application', 'user']]
        ordering = ['-application__reg_number', 'user__username']
    
    session = models.ForeignKey(
        VotingSession,
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Сессия голосования'
    )
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='votes',
        verbose_name='Заявка',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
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
        """Валидация: голосующий и заявление должны быть привязаны к текущей сессии."""
        if not self.session.voters.filter(id=self.user.id).exists():
            raise ValidationError(
                f'Голосующий {self.user.username} не включен в сессию'
            )
        
        if self.application.voting_session != self.session:
            raise ValidationError(
                f'Заявление {self.application.reg_number} не включено в эту сессию'
            )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)