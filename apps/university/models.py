from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class University(models.Model):
    name = models.CharField('название', max_length=255, unique=True)

    class Meta:
        verbose_name = 'университет'
        verbose_name_plural = 'университеты'

    def __str__(self) -> str:
        return self.name
    

class Faculty(models.Model):
    name = models.CharField('название', max_length=255, unique=True)
    dean_last_name = models.CharField('фамилия декана', max_length=255)
    dean_first_name = models.CharField('имя декана', max_length=255)
    dean_patronymic = models.CharField('отчество декана', max_length=255, blank=True)

    class Meta:
        verbose_name = 'факультет'
        verbose_name_plural = 'факультеты'

    def __str__(self) -> str:
        return self.name

    @property
    def dean_full_name(self) -> str:
        """Возвращает полное ФИО декана для печатных форм Word."""
        return f"{self.dean_last_name} {self.dean_first_name} {self.dean_patronymic}".strip()


class EducationLevel(models.Model):
    name = models.CharField('название', max_length=255, unique=True)

    class Meta:
        verbose_name = 'уровень обучения'
        verbose_name_plural = 'уровни обучения'

    def __str__(self) -> str:
        return self.name


class Specialty(models.Model):
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.PROTECT,
        related_name='specialties',
        verbose_name='факультет',
    )
    specialty_code = models.CharField('код специальности', max_length=100, unique=True)
    name = models.CharField('название специальности', max_length=255)
    
    # Заменили на PROTECT
    education_level = models.ForeignKey(
        EducationLevel,
        on_delete=models.PROTECT,
        related_name='specialties',
        verbose_name='уровень обучения',
    )

    class Meta:
        verbose_name = 'специальность'
        verbose_name_plural = 'специальности'
        ordering = ['specialty_code']

    def __str__(self) -> str:
        return f"{self.specialty_code} {self.name}"


class Fgos(models.Model):
    name = models.CharField('название', max_length=255, unique=True)

    class Meta:
        verbose_name = 'ФГОС'
        verbose_name_plural = 'ФГОС'

    def __str__(self) -> str:
        return self.name


class Profile(models.Model):
    class Language(models.TextChoices):
        RUSSIAN = 'ru', 'Русский'
        ENGLISH = 'en', 'Английский'
        DEUTSCH = 'de', 'Немецкий'
        OTHER = 'other', 'Другой'
    
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.CASCADE,
        related_name='profiles',
        verbose_name='специальность',
    )
    name = models.CharField('название профиля', max_length=255)
    fgos = models.ForeignKey(
        Fgos,
        on_delete=models.PROTECT,
        related_name='profiles',
        verbose_name='ФГОС',
    )
    study_years = models.PositiveSmallIntegerField(
        'года обучения',
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    language = models.CharField(
        'Язык преподавания',
        max_length=20,
        choices=Language.choices,
        default=Language.RUSSIAN
    )

    class Meta:
        verbose_name = 'профиль'
        verbose_name_plural = 'профили'

    def __str__(self) -> str:
        return f"{self.specialty.name} ({self.specialty.education_level.name}) — {self.name}"


class Potok(models.Model):
    class StudyForm(models.TextChoices):
        FULL_TIME = 'full_time', 'Очная'
        PART_TIME = 'part_time', 'Заочная'
        PART_TIME_EXTENDED = 'part_time_extended', 'Очно-заочная'
        EVENING = 'evening', 'Вечерняя'
        
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='potoki',
        verbose_name='профиль',
    )
    name = models.CharField('название потока (курса/группы)', max_length=255)
    budget_places = models.PositiveIntegerField(
        'количество бюджетных мест',
        default=0,
    )
    paid_places = models.PositiveIntegerField(
        'количество платных мест',
        default=0,
    )
    study_form = models.CharField(
        'Форма обучения',
        max_length=30,
        choices=StudyForm.choices,
        default=StudyForm.FULL_TIME
    )

    class Meta:
        verbose_name = 'поток'
        verbose_name_plural = 'потоки'
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'name', 'study_form'],
                name='unique_profile_potok_form'
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} [{self.get_study_form_display()}] — {self.profile.name}"