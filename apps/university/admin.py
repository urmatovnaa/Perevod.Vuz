from django.contrib import admin

<<<<<<< Updated upstream
from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyLanguage
=======
from unfold.admin import ModelAdmin
from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyForm, EducationLevel, SpecialtyEducationLevel, ProfileStudyForm
>>>>>>> Stashed changes


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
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
<<<<<<< Updated upstream
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code', 'education_level')
    list_filter = ('faculty', 'education_level')
=======
class SpecialtyAdmin(ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code')
    list_filter = ('faculty',)
>>>>>>> Stashed changes
    search_fields = ('name', 'specialty_code')


@admin.register(SpecialtyEducationLevel)
class SpecialtyEducationLevelAdmin(ModelAdmin):
    list_display = ('specialty', 'education_level')
    list_filter = ('specialty', 'education_level')
    search_fields = ('specialty__name', 'education_level__name')


@admin.register(Fgos)
class FgosAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Profile)
<<<<<<< Updated upstream
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'study_form')
    list_filter = ('study_form', 'fgos')
    search_fields = ('name',)


@admin.register(StudyLanguage)
class StudyLanguageAdmin(admin.ModelAdmin):
    list_display = ('profile', 'language')
    list_filter = ('language',)
=======
class ProfileAdmin(ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'get_languages_display')
    list_filter = ('fgos',)
    search_fields = ('name',)


@admin.register(ProfileStudyForm)
class ProfileStudyFormAdmin(ModelAdmin):
    list_display = ('profile', 'study_form')
    list_filter = ('profile', 'study_form')
    search_fields = ('profile__name', 'study_form__name')
>>>>>>> Stashed changes


@admin.register(Potok)
class PotokAdmin(admin.ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
