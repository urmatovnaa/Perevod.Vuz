from django.contrib import admin

from unfold.admin import ModelAdmin
from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyLanguage


@admin.register(Faculty)
class FacultyAdmin(ModelAdmin):
    list_display = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')
    search_fields = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')


@admin.register(Specialty)
class SpecialtyAdmin(ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code', 'education_level')
    list_filter = ('faculty', 'education_level')
    search_fields = ('name', 'specialty_code')


@admin.register(Fgos)
class FgosAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'study_form')
    list_filter = ('study_form', 'fgos')
    search_fields = ('name',)


@admin.register(StudyLanguage)
class StudyLanguageAdmin(ModelAdmin):
    list_display = ('profile', 'language')
    list_filter = ('language',)


@admin.register(Potok)
class PotokAdmin(ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
