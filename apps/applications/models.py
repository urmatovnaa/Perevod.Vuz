from django.conf import settings
from django.db import models


class Application(models.Model):
    class TypeApplication(models.TextChoices):
        TRANSFER = 'transfer', 'Перевод'
        RESTORATION = 'restoration', 'Восстановление'
        INDIVIDUAL_PLAN = 'individual_plan', 'Индивидуальный план'

    class FinancialForm(models.TextChoices):
        BUDGET = 'budget', 'Бюджет'
        PAID = 'paid', 'Платно'

    class Status(models.TextChoices):
        PK_FILLED = 'pk_filled', 'ПК заполнила'
        DIRECTORS_REVIEW = 'directors_review', 'Директора смотрят'
        ARCHIVED = 'archived', 'Архив'

    class Verdict(models.TextChoices):
        ENROLL = 'enroll', 'Зачислить'
        REJECT = 'reject', 'Отказать'
        OTHER = 'other', 'Другое'

    reg_number = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Регистрационный номер',
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name='Студент',
    )
    type_application = models.CharField(
        max_length=32,
        choices=TypeApplication.choices,
        verbose_name='Тип заявки',
    )
    financial_form = models.CharField(
        max_length=16,
        choices=FinancialForm.choices,
        verbose_name='Финансовая форма',
    )
    academic_difference = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Академическая разница',
    )
    priority = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Приоритет',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PK_FILLED,
        verbose_name='Статус',
    )
    minor_documents = models.TextField(
        blank=True,
        verbose_name='Дополнительные документы (грамоты, фото)',
    )
    comm_student = models.TextField(
        blank=True,
        verbose_name='Комментарий о студенте от ПК',
    )
    comm_verdict = models.TextField(
        blank=True,
        verbose_name='Комментарий о вердикте',
    )
    verdict = models.CharField(
        max_length=32,
        blank=True,
        choices=Verdict.choices,
        verbose_name='Вердикт',
        null=True,
    )
    potok = models.ForeignKey(
        'university.Potok',
        on_delete=models.PROTECT,
        related_name='potok_applications',
        verbose_name='Поток',
    )
    voting_session = models.ForeignKey(
        'voting.VotingSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='session_applications',
        verbose_name='Сессия голосования',
    )

    class Meta:
        verbose_name = 'заявка на перевод'
        verbose_name_plural = 'заявки на перевод'
        ordering = ['-priority', 'reg_number']

        constraints = [
            models.UniqueConstraint(
                fields=['student', 'potok'], 
                name='unique_student_potok'
            )
        ]

    def __str__(self) -> str:
        return f"№ {self.reg_number} ({self.student} — {self.get_type_application_display()})"


class Grades(models.Model):
    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name='grades',
        verbose_name='заявка',
    )
    count_5 = models.PositiveSmallIntegerField(default=0, verbose_name='Кол-во 5')
    count_4 = models.PositiveSmallIntegerField(default=0, verbose_name='Кол-во 4')
    count_3 = models.PositiveSmallIntegerField(default=0, verbose_name='Кол-во 3')
    count_pass = models.PositiveSmallIntegerField(default=0, verbose_name='Кол-во зачетов')

    class Meta:
        verbose_name = 'оценки'
        verbose_name_plural = 'оценки'

    def __str__(self) -> str:
        return f'Оценки: {self.application.reg_number}'
    
    @property
    def average_grade(self) -> float:
        total_graded_exams = self.count_5 + self.count_4 + self.count_3
        if total_graded_exams == 0:
            return 0.0
        total_points = (self.count_5 * 5) + (self.count_4 * 4) + (self.count_3 * 3)
        return round(total_points / total_graded_exams, 2)


class BenefitType(models.Model):
    name = models.CharField(max_length=255, verbose_name='Название')

    class Meta:
        verbose_name = 'тип льготы'
        verbose_name_plural = 'типы льгот'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Benefit(models.Model):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='benefits',
        verbose_name='заявка',
    )
    type = models.ForeignKey(
        BenefitType,
        on_delete=models.PROTECT,
        related_name='linked_benefits',
        verbose_name='Тип льготы',
    )
    text = models.TextField(verbose_name='Описание в контексте студента')

    class Meta:
        verbose_name = 'льгота'
        verbose_name_plural = 'льготы'

    def __str__(self) -> str:
        return f'{self.type} ({self.application.reg_number})'


class Transfer(models.Model):
    class StudyForm(models.TextChoices):
        FULL_TIME = 'full_time', 'Очная'
        PART_TIME = 'part_time', 'Заочная'
        PART_TIME_EXTENDED = 'part_time_extended', 'Очно-заочная'
        EVENING = 'evening', 'Вечерняя'

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name='transfer_info',
        verbose_name='Заявка',
    )
    university = models.ForeignKey(
        'university.University',
        on_delete=models.PROTECT,
        related_name='transfers',
        verbose_name='университет',
    )
    specialty = models.ForeignKey(
        'university.Specialty',
        on_delete=models.PROTECT,
        related_name='transfers',
        verbose_name='специальность',
    )
    profile = models.CharField('профиль', max_length=255)
    study_form = models.CharField(
        'Форма обучения',
        max_length=20,
        choices=StudyForm.choices,
        default=StudyForm.FULL_TIME
    )

    class Meta:
        verbose_name = 'Информация о прежнем месте обучения'
        verbose_name_plural = 'Информация о прежних местах обучения'

    def __str__(self) -> str:
        return f'{self.application.reg_number} → {self.university}'


class ApplicationNote(models.Model):
    """Примечание к заявке в рамках сессии голосования."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        COMMISSION_MEMBER = 'commission_member', 'Член комиссии'
        VOTER = 'voter', 'Голосующий'

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name='Заявка',
    )
    session = models.ForeignKey(
        'voting.VotingSession',
        on_delete=models.CASCADE,
        related_name='application_notes',
        verbose_name='Сессия голосования',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='application_notes',
        verbose_name='Автор',
    )
    author_role = models.CharField(
        max_length=20,
        choices=Role.choices,
        verbose_name='Роль автора',
    )
    text = models.TextField(verbose_name='Текст примечания')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'примечание к заявке'
        verbose_name_plural = 'примечания к заявкам'
        ordering = ['created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['session', 'application', 'author'],
                name='unique_note_per_user_per_application',
            )
        ]

    def __str__(self) -> str:
        return f'Примечание к {self.application.id} ({self.get_author_role_display()})'