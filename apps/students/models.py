from django.db import models


class Student(models.Model):
    last_name = models.CharField('фамилия', max_length=255)
    first_name = models.CharField('имя', max_length=255)
    patronymic = models.CharField('отчество', max_length=255, blank=True)
    snils = models.CharField('СНИЛС', max_length=255, unique=True)

    class Meta:
        verbose_name = 'студент'
        verbose_name_plural = 'студенты'

    def __str__(self) -> str:
        parts = [self.last_name, self.first_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return ' '.join(parts)


class StudentLanguage(models.Model):
    class Language(models.TextChoices):
        RUSSIAN = 'ru', 'Русский'
        ENGLISH = 'en', 'Английский'
        OTHER = 'other', 'Другой'

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='languages',
        verbose_name='студент',
    )
    language = models.CharField(
        'язык',
        max_length=10,
        choices=Language.choices,
    )

    class Meta:
        verbose_name = 'язык студента'
        verbose_name_plural = 'языки студента'
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'language'],
                name='students_studentlanguage_student_language_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.student} — {self.get_language_display()}'


class Citizenship(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'гражданство'
        verbose_name_plural = 'гражданства'

    def __str__(self) -> str:
        return self.name


class StudentCitizenship(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='student_citizenships',
        verbose_name='студент',
    )
    citizenship = models.ForeignKey(
        Citizenship,
        on_delete=models.CASCADE,
        related_name='student_citizenships',
        verbose_name='гражданство',
    )

    class Meta:
        verbose_name = 'гражданство студента'
        verbose_name_plural = 'гражданства студента'
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'citizenship'],
                name='students_studentcitizenship_student_citizenship_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.student} — {self.citizenship}'


class EventType(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'тип события'
        verbose_name_plural = 'типы событий'

    def __str__(self) -> str:
        return self.name


class StudentHistory(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='history',
        verbose_name='студент',
    )
    event_type = models.ForeignKey(
        EventType,
        on_delete=models.PROTECT,
        related_name='student_history',
        verbose_name='тип события',
    )
    document = models.TextField('документ', blank=True)
    date = models.DateField('дата')
    reason = models.TextField('причина', blank=True)

    class Meta:
        verbose_name = 'история студента'
        verbose_name_plural = 'история студента'
        ordering = ['-date', '-pk']

    def __str__(self) -> str:
        return f'{self.student} — {self.event_type} ({self.date})'


class University(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'университет'
        verbose_name_plural = 'университеты'

    def __str__(self) -> str:
        return self.name


class Transfer(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='transfers',
        verbose_name='студент',
    )
    university = models.ForeignKey(
        University,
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
    study_form = models.CharField('форма обучения', max_length=255)

    class Meta:
        verbose_name = 'перевод'
        verbose_name_plural = 'переводы'

    def __str__(self) -> str:
        return f'{self.student} → {self.university}'
