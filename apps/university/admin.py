from django.contrib import admin

from .models import Faculty, Fgos, Potok, Profile, Specialty


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')
    search_fields = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code', 'education_level')
    list_filter = ('faculty', 'education_level')
    search_fields = ('name', 'specialty_code')


@admin.register(Fgos)
class FgosAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'study_form', 'language')
    list_filter = ('study_form', 'language', 'fgos')
    search_fields = ('name',)


@admin.register(Potok)
class PotokAdmin(admin.ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
