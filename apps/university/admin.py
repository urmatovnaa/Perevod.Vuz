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
    SpecialtyEducationLevel,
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


# Изменено наследование на TabularInline из unfold
class SpecialtyEducationLevelInline(TabularInline):
    """Inline для уровней обучения специальности"""
    model = SpecialtyEducationLevel
    extra = 1
    verbose_name = 'уровень обучения'
    verbose_name_plural = 'уровни обучения'


@admin.register(Specialty)
class SpecialtyAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'faculty', 'specialty_code')
    list_filter = ('faculty',)
    search_fields = ('name', 'specialty_code')
    autocomplete_fields= ('faculty', )
    inlines = [SpecialtyEducationLevelInline]


@admin.register(Fgos)
class FgosAdmin(CommissionMemberModelAdmin):
    search_fields = ('name',)


@admin.register(Profile)
class ProfileAdmin(CommissionMemberModelAdmin):
    # Заменили системный get_languages_display на наш кастомный метод display_languages
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'display_languages', 'display_study_forms')
    list_filter = ('fgos',)
    search_fields = ('name',)
    autocomplete_fields= ('specialty', 'fgos')

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        form.base_fields['languages'] = forms.MultipleChoiceField(
            choices=Profile.Language.choices,
            widget=UnfoldAdminSelectMultipleWidget,
            label='Языки владения',
            required=False
        )

        form.base_fields['study_forms'] = forms.MultipleChoiceField(
            choices=Profile.StudyForm.choices,
            widget=UnfoldAdminSelectMultipleWidget,
            label='Формы обучения',
            required=False
        )
        return form

    @admin.display(description='Языки владения')
    def display_languages(self, obj):
        if not obj.languages:
            return "-"
        choices_dict = dict(Profile.Language.choices)
        return ", ".join([choices_dict.get(lang, lang) for lang in obj.languages])
    
    @admin.display(description='Формы обучения')
    def display_study_forms(self, obj):
        if not obj.study_forms:
            return "-"
        choices_dict = dict(Profile.StudyForm.choices)
        return ", ".join([choices_dict.get(form, form) for form in obj.study_forms])


@admin.register(Potok)
class PotokAdmin(CommissionMemberModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)
    search_fields = ('name', 'profile__name')
    autocomplete_fields= ('profile', )

@admin.register(University)
class UniversityAdmin(CommissionMemberModelAdmin):
    search_fields = ('name',)