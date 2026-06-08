from django import forms
from django.contrib import admin
# Импортируем TabularInline из темы unfold, чтобы инлайны не ломали дизайн
from unfold.admin import ModelAdmin, TabularInline
from unfold.widgets import UnfoldAdminSelectMultipleWidget

from .models import (
    EducationLevel,
    Faculty,
    Fgos,
    Potok,
    Profile,
    ProfileStudyForm,
    Specialty,
    SpecialtyEducationLevel,
    StudyForm,
)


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


# Изменено наследование на TabularInline из unfold
class SpecialtyEducationLevelInline(TabularInline):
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


# Изменено наследование на TabularInline из unfold
class ProfileStudyFormInline(TabularInline):
    """Inline для форм обучения профиля"""
    model = ProfileStudyForm
    extra = 1
    verbose_name = 'форма обучения'
    verbose_name_plural = 'формы обучения'


@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    # Заменили системный get_languages_display на наш кастомный метод display_languages
    list_display = ('name', 'specialty', 'fgos', 'study_years', 'display_languages')
    list_filter = ('fgos',)
    search_fields = ('name',)
    inlines = [ProfileStudyFormInline]

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        # Подменяем текстовое поле на красивый мультиселект от Unfold
        form.base_fields['languages'] = forms.MultipleChoiceField(
            choices=Profile.Language.choices,
            widget=UnfoldAdminSelectMultipleWidget,
            label='Языки владения',
            required=False
        )
        return form

    @admin.display(description='Языки владения')
    def display_languages(self, obj):
        """Красиво выводит список выбранных языков через запятую в списке профилей"""
        if not obj.languages:
            return "-"
        # Создаем словарь для быстрого поиска человекочитаемых названий: {'ru': 'Русский', 'en': 'Английский'}
        choices_dict = dict(Profile.Language.choices)
        return ", ".join([choices_dict.get(lang, lang) for lang in obj.languages])


@admin.register(Potok)
class PotokAdmin(ModelAdmin):
    list_display = ('name', 'profile', 'budget_places', 'paid_places')
    list_filter = ('profile',)