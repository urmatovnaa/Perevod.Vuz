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
        Высокоэффективный подсчет результатов по заявлению за ОДИН запрос к БД.
        Возвращает (accepted: bool, votes_for: int, votes_against: int)
        """
        # Агрегируем голоса в один проход базы данных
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
        """
        Проверяет, завершено ли голосование по всем заявлениям.
        """
        total_voters = self.get_total_voters_count()
        if total_voters == 0:
            return False
        
        applications_count = self.session_applications.count()
        if applications_count == 0:
            return False
            
        total_votes_needed = applications_count * total_voters
        return self.votes.count() >= total_votes_needed
    
    #
    def can_be_completed(self) -> tuple[bool, list[str]]:
        """
        Проверяет, можно ли завершить сессию.
        Возвращает (можно_завершить, список_ошибок)
        """
        errors = []
        
        # Проверяем, что есть голосующие
        if self.voters.count() == 0:
            errors.append("В сессии нет голосующих")
            return False, errors
        
        # Проверяем, что есть заявления
        if self.session_applications.count() == 0:
            errors.append("В сессии нет заявлений")
            return False, errors
        
        # Проверяем каждое заявление
        for application in self.session_applications.all():
            collected_votes = self.votes.filter(application=application).count()
            total_voters = self.voters.count()
            
            if collected_votes < total_voters:
                errors.append(
                    f"По заявлению {application.reg_number} проголосовало "
                    f"{collected_votes} из {total_voters} голосующих"
                )
        
        return len(errors) == 0, errors

    def _check_vacancies(self, application) -> tuple[bool, str]:
        """
        Проверяет наличие вакантных мест для заявления.
        Возвращает (есть_места, сообщение_об_ошибке)
        """
        # Получаем вакантные места для потока заявления в этой сессии
        vacancy = self.vacancies.filter(potok=application.potok).first()
        
        if not vacancy:
            return False, f"Для потока {application.potok.name} не выделены места в этой сессии"
        
        # Определяем форму обучения (бюджет/платно)
        if application.financial_form == Application.FinancialForm.BUDGET:
            available_places = vacancy.budget_places
            places_type = "бюджетных"
        else:
            available_places = vacancy.paid_places
            places_type = "платных"
        
        # Считаем, сколько уже зачислено на этот поток в этой сессии
        # (заявления с вердиктом ENROLL)
        already_enrolled = Application.objects.filter(
            potok=application.potok,
            voting_session=self,
            verdict=Application.Verdict.ENROLL
        ).count()
        
        # Проверяем, есть ли свободные места
        if available_places <= already_enrolled:
            return False, f"Нет свободных {places_type} мест для потока {application.potok.name}"
        
        return True, ""

    def calculate_and_set_verdicts(self) -> dict:
        """
        Вычисляет и проставляет вердикты по всем заявлениям в сессии.
        Учитывает наличие вакантных мест.
        Возвращает словарь с результатами.
        """
        results = {}
        
        # Сначала собираем все заявления и их результаты голосования
        applications_data = []
        for application in self.session_applications.all():
            accepted, votes_for, votes_against = self.calculate_result_for_application(application)
            
            # Проверяем наличие вакантных мест
            has_vacancy, vacancy_message = self._check_vacancies(application)
            
            applications_data.append({
                'application': application,
                'accepted': accepted,
                'votes_for': votes_for,
                'votes_against': votes_against,
                'has_vacancy': has_vacancy,
                'vacancy_message': vacancy_message,
            })
        
        # Теперь сортируем по приоритету и решаем, кто попадает на места
        # Сортируем по убыванию приоритета (чем меньше число, тем выше приоритет)
        applications_data.sort(key=lambda x: x['application'].priority)
        
        # Для каждого потока отслеживаем занятые места
        occupied_places = {}  # {potok_id: {'budget': count, 'paid': count}}
        
        for data in applications_data:
            application = data['application']
            
            # Если заявление не прошло голосование - сразу отказ
            if not data['accepted']:
                application.verdict = Application.Verdict.REJECT
                application.comm_verdict = "Не прошел по голосованию"
                application.save(update_fields=['verdict', 'comm_verdict'])
                
                results[application.id] = {
                    'reg_number': application.reg_number,
                    'verdict': application.get_verdict_display(),
                    'votes_for': data['votes_for'],
                    'votes_against': data['votes_against'],
                    'reason': 'Не прошел по голосованию'
                }
                continue
            
            # Если нет вакантных мест - отказ
            if not data['has_vacancy']:
                application.verdict = Application.Verdict.REJECT
                application.comm_verdict = data['vacancy_message']
                application.save(update_fields=['verdict', 'comm_verdict'])
                
                results[application.id] = {
                    'reg_number': application.reg_number,
                    'verdict': application.get_verdict_display(),
                    'votes_for': data['votes_for'],
                    'votes_against': data['votes_against'],
                    'reason': data['vacancy_message']
                }
                continue
            
            # Проверяем, есть ли еще места в этом потоке
            potok_id = application.potok_id
            if potok_id not in occupied_places:
                occupied_places[potok_id] = {'budget': 0, 'paid': 0}
            
            # Определяем тип мест
            if application.financial_form == Application.FinancialForm.BUDGET:
                place_type = 'budget'
                vacancy = self.vacancies.filter(potok=application.potok).first()
                total_places = vacancy.budget_places if vacancy else 0
            else:
                place_type = 'paid'
                vacancy = self.vacancies.filter(potok=application.potok).first()
                total_places = vacancy.paid_places if vacancy else 0
            
            # Проверяем, есть ли свободные места с учетом уже занятых
            if occupied_places[potok_id][place_type] < total_places:
                # Есть место - зачисляем
                application.verdict = Application.Verdict.ENROLL
                application.comm_verdict = ""
                application.save(update_fields=['verdict', 'comm_verdict'])
                
                # Увеличиваем счетчик занятых мест
                occupied_places[potok_id][place_type] += 1
                
                results[application.id] = {
                    'reg_number': application.reg_number,
                    'verdict': application.get_verdict_display(),
                    'votes_for': data['votes_for'],
                    'votes_against': data['votes_against'],
                    'reason': 'Зачислен'
                }
            else:
                # Мест нет - отказ
                application.verdict = Application.Verdict.REJECT
                application.comm_verdict = "Отсутствие вакантных мест (приоритет ниже)"
                application.save(update_fields=['verdict', 'comm_verdict'])
                
                results[application.id] = {
                    'reg_number': application.reg_number,
                    'verdict': application.get_verdict_display(),
                    'votes_for': data['votes_for'],
                    'votes_against': data['votes_against'],
                    'reason': 'Отсутствие вакантных мест (приоритет ниже)'
                }
        
        return results
    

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
        """
        Валидация: нельзя выделить больше мест, чем есть в потоке.
        """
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