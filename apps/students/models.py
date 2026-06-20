from django.core.exceptions import ValidationError
from django.db import models
<<<<<<< Updated upstream
from multiselectfield import MultiSelectField
from apps.university.models import StudyForm
=======
from django.contrib.postgres.fields import ArrayField
from apps.university.models import StudyForm, Language


class StudentLanguage(models.Model):
    """Связь студента с языками (аналог StudentCitizenship)"""
    
    student = models.ForeignKey(
        'Student',
        on_delete=models.CASCADE,
        related_name='student_languages',
        verbose_name='студент',
    )
    language = models.ForeignKey(
        'university.Language',
        on_delete=models.CASCADE,
        related_name='student_languages',
        verbose_name='язык',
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
        return f'{self.student} — {self.language}'
>>>>>>> Stashed changes


class Student(models.Model):
    last_name = models.CharField('фамилия', max_length=255)
    first_name = models.CharField('имя', max_length=255)
    patronymic = models.CharField('отчество', max_length=255, blank=True)
    snils = models.CharField('СНИЛС', max_length=255, unique=True)

<<<<<<< Updated upstream
    languages = MultiSelectField(
        'Языки владения',
        choices=Language.choices,
        max_length=20,
        default=['ru']
    )

=======
>>>>>>> Stashed changes
    class Meta:
        verbose_name = 'студент'
        verbose_name_plural = 'студенты'

    def __str__(self) -> str:
        parts = [self.last_name, self.first_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return ' '.join(parts)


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
    status_reason = models.BooleanField('статус причины', default=False)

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

    class Meta:
        verbose_name = 'перевод'
        verbose_name_plural = 'переводы'

    def __str__(self) -> str:
        return f'{self.student} → {self.university}'


class TransferStudyForm(models.Model):
    transfer = models.ForeignKey(
        Transfer,
        on_delete=models.CASCADE,
        related_name='transfer_study_forms',
        verbose_name='перевод',
    )
    study_form = models.ForeignKey(
        StudyForm,
        on_delete=models.CASCADE,
        related_name='transfer_study_forms',
        verbose_name='форма обучения',
    )

    class Meta:
        verbose_name = 'форма обучения перевода'
        verbose_name_plural = 'формы обучения перевода'
        constraints = [
            models.UniqueConstraint(
                fields=['transfer', 'study_form'],
                name='students_transfer_study_form_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.transfer} - {self.study_form}'
