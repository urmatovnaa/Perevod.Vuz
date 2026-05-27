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

    
@admin.register(Specialty)
class SpecialtyAdmin(ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code')
    list_filter = ('faculty',)
    search_fields = ('name', 'specialty_code')


@admin.register(SpecialtyEducationLevel)
class SpecialtyEducationLevelAdmin(ModelAdmin):
    list_display = ('specialty', 'education_level')
    list_filter = ('specialty', 'education_level')
    search_fields = ('specialty__name', 'education_level__name')


@admin.register(Fgos)
class FgosAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'get_languages_display')
    list_filter = ('fgos',)
    search_fields = ('name',)


@admin.register(ProfileStudyForm)
class ProfileStudyFormAdmin(ModelAdmin):
    list_display = ('profile', 'study_form')
    list_filter = ('profile', 'study_form')
    search_fields = ('profile__name', 'study_form__name')


@admin.register(Potok)
class PotokAdmin(ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
