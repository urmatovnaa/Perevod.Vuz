from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Faculty(models.Model):
    name = models.CharField('название', max_length=255)
    dean_last_name = models.CharField('фамилия декана', max_length=255)
    dean_first_name = models.CharField('имя декана', max_length=255)
    dean_patronymic = models.CharField('отчество декана', max_length=255, blank=True)

    class Meta:
        verbose_name = 'факультет'
        verbose_name_plural = 'факультеты'

    def __str__(self) -> str:
        return self.name


class Specialty(models.Model):
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE,
        related_name='specialties',
        verbose_name='факультет',
    )
    specialty_code = models.CharField('код специальности', max_length=100)
    name = models.CharField('название специальности', max_length=255)
    education_level = models.CharField('уровень обучения', max_length=255)

    class Meta:
        verbose_name = 'специальность'
        verbose_name_plural = 'специальности'

    def __str__(self) -> str:
        return self.name


class Fgos(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'ФГОС'
        verbose_name_plural = 'ФГОС'

    def __str__(self) -> str:
        return self.name


class Profile(models.Model):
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
    study_form = models.CharField('форма обучения', max_length=100)

    class Meta:
        verbose_name = 'профиль'
        verbose_name_plural = 'профили'

    def __str__(self) -> str:
        return self.name


class StudyLanguage(models.Model):
    class Language(models.TextChoices):
        RUSSIAN = 'ru', 'Русский'
        ENGLISH = 'en', 'Английский'
        OTHER = 'other', 'Другой'

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='study_languages',
        verbose_name='профиль',
    )
    language = models.CharField(
        'язык',
        max_length=10,
        choices=Language.choices,
    )

    class Meta:
        verbose_name = 'язык обучения'
        verbose_name_plural = 'языки обучения'
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'language'],
                name='university_studylanguage_profile_language_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.profile} — {self.get_language_display()}'


class Potok(models.Model):
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='potoki',
        verbose_name='профиль',
    )
    name = models.CharField('название', max_length=255)
    budget_places = models.PositiveIntegerField(
        'количество бюджетных мест',
        default=0,
    )
    paid_places = models.PositiveIntegerField(
        'количество платных мест',
        default=0,
    )

    class Meta:
        verbose_name = 'поток'
        verbose_name_plural = 'потоки'

    def __str__(self) -> str:
        return self.name
