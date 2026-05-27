from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyForm, EducationLevel, SpecialtyEducationLevel, ProfileStudyForm


@admin.register(Faculty)
class FacultyAdmin(ModelAdmin):
    list_display = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')
    search_fields = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')


@admin.register(StudyForm)
class StudyFormAdmin(ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(EducationLevel)
class EducationLevelAdmin(ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)



class SpecialtyEducationLevelInline(admin.TabularInline):
    """Inline для уровней обучения специальности"""
    model = SpecialtyEducationLevel
    extra = 1
    verbose_name = 'уровень обучения'
    verbose_name_plural = 'уровни обучения'


@admin.register(Specialty)
class SpecialtyAdmin(ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code')
    list_filter = ('faculty',)
    search_fields = ('name', 'specialty_code')
    inlines = [SpecialtyEducationLevelInline]


@admin.register(Fgos)
class FgosAdmin(ModelAdmin):
    search_fields = ('name',)


class ProfileStudyFormInline(admin.TabularInline):
    """Inline для форм обучения профиля"""
    model = ProfileStudyForm
    extra = 1
    verbose_name = 'форма обучения'
    verbose_name_plural = 'формы обучения'
    

@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'get_languages_display')
    list_filter = ('fgos',)
    search_fields = ('name',)
    inlines = [ProfileStudyFormInline]


@admin.register(Potok)
class PotokAdmin(ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
