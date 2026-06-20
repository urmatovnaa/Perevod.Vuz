from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from multiselectfield import MultiSelectField

class Language(models.Model):
    """Модель для языков"""
    name = models.CharField('Название', max_length=255)
    code = models.CharField('Код', max_length=10, unique=True)

    class Meta:
        verbose_name = 'Язык'
        verbose_name_plural = 'Языки'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class ProfileLanguage(models.Model):
    """Связь профиля с языками"""
    
    profile = models.ForeignKey(
        'Profile',
        on_delete=models.CASCADE,
        related_name='profile_languages',
        verbose_name='профиль',
    )
    language = models.ForeignKey(
        'Language',
        on_delete=models.CASCADE,
        related_name='profile_languages',
        verbose_name='язык',
    )

    class Meta:
        verbose_name = 'язык профиля'
        verbose_name_plural = 'языки профиля'
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'language'],
                name='university_profilelanguage_profile_language_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.profile} — {self.language}'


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


class StudyForm(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'форма обучения'
        verbose_name_plural = 'формы обучения'

    def __str__(self) -> str:
        return self.name


class EducationLevel(models.Model):
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'уровень обучения'
        verbose_name_plural = 'уровни обучения'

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

    class Meta:
        verbose_name = 'специальность'
        verbose_name_plural = 'специальности'

    def __str__(self) -> str:
        return self.name


class SpecialtyEducationLevel(models.Model):
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.CASCADE,
        related_name='specialty_education_levels',
        verbose_name='специальность',
    )
    education_level = models.ForeignKey(
        EducationLevel,
        on_delete=models.CASCADE,
        related_name='specialty_education_levels',
        verbose_name='уровень обучения',
    )

    class Meta:
        verbose_name = 'уровень обучения специальности'
        verbose_name_plural = 'уровни обучения специальности'
        constraints = [
            models.UniqueConstraint(
                fields=['specialty', 'education_level'],
                name='university_specialty_education_level_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.specialty} - {self.education_level}'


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
<<<<<<< Updated upstream
    languages = MultiSelectField(
        'Языки преподавания',
        choices=Language.choices,
        max_length=128,
        default='ru'
    )

=======
    
>>>>>>> Stashed changes
    class Meta:
        verbose_name = 'профиль'
        verbose_name_plural = 'профили'

    def __str__(self) -> str:
        return self.name


class ProfileStudyForm(models.Model):
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='profile_study_forms',
        verbose_name='профиль',
    )
    study_form = models.ForeignKey(
        StudyForm,
        on_delete=models.CASCADE,
        related_name='profile_study_forms',
        verbose_name='форма обучения',
    )

    class Meta:
        verbose_name = 'форма обучения профиля'
        verbose_name_plural = 'формы обучения профиля'
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'study_form'],
                name='university_profile_study_form_unique',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.profile} - {self.study_form}'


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
