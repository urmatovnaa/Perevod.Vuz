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


    votes_for = models.PositiveSmallIntegerField(
        'Голосов ЗА',
        default=0,
        blank=True,
        help_text='Заполняется автоматически при голосовании'
    )
    votes_against = models.PositiveSmallIntegerField(
        'Голосов ПРОТИВ',
        default=0,
        blank=True,
        help_text='Заполняется автоматически при голосовании'
    )
    is_voting_completed = models.BooleanField(
        'Голосование завершено',
        default=False,
        help_text='True, если все эксперты проголосовали'
    )
    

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
    )
    potok = models.ForeignKey(
        'university.Potok',
        on_delete=models.PROTECT,
        related_name='potok_applications',
        verbose_name='Поток',
    )
<<<<<<< Updated upstream
    voting_session = models.IntegerField(
=======
    '''
    voting_session = models.ForeignKey(
        'voting.VotingSession',
        on_delete=models.SET_NULL,
>>>>>>> Stashed changes
        null=True,
        blank=True,
        verbose_name='Сессия голосования',
<<<<<<< Updated upstream
        help_text='Заглушка, свяжем позже.',
    )
=======
    )'''
>>>>>>> Stashed changes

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
        return self.reg_number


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
