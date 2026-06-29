from django import forms
from django.contrib import admin
from unfold.admin import TabularInline
from unfold.widgets import UnfoldAdminSelectMultipleWidget

from apps.users.admin_permissions import CommissionMemberModelAdmin

from .models import (
    EducationLevel,
    Faculty,
    Fgos,
    Potok,
    Profile,
    Specialty,
    University
)


@admin.register(Faculty)
class FacultyAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')
    search_fields = ('name', 'dean_last_name', 'dean_first_name', 'dean_patronymic')


@admin.register(EducationLevel)
class EducationLevelAdmin(CommissionMemberModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Specialty)
class SpecialtyAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code')
    list_filter = ('faculty',)
    search_fields = ('name', 'specialty_code')
    autocomplete_fields= ('faculty', )


@admin.register(Fgos)
class FgosAdmin(CommissionMemberModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Profile)
class ProfileAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'language_display')
    list_filter = ('fgos',)
    search_fields = ('name',)
    autocomplete_fields= ('specialty', 'fgos')

    @admin.display(description='Язык преподавания')
    def language_display(self, obj):
        return obj.get_language_display()


@admin.register(Potok)
class PotokAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places', 'study_form_display')
    list_filter = ('profile',)
    search_fields = ('name', 'profile__name')
    autocomplete_fields= ('profile', )

    @admin.display(description='Форма обучения')
    def study_form_display(self, obj):
        return obj.get_study_form_display()

@admin.register(University)
class UniversityAdmin(CommissionMemberModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)