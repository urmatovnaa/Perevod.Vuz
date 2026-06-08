from django.contrib import admin
from django import forms

from unfold.widgets import UnfoldAdminSelectMultipleWidget  # Импортируем виджет Unfold
from unfold.admin import ModelAdmin

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    Transfer,
    University,
    TransferStudyForm,
)

class StudentCitizenshipInline(admin.StackedInline):
    """Inline для гражданств студента"""
    model = StudentCitizenship
    extra = 1
    verbose_name = 'гражданство'
    verbose_name_plural = 'гражданства'


class StudentHistoryInline(admin.StackedInline):
    """Inline для истории студента"""
    model = StudentHistory
    extra = 1
    verbose_name = 'запись в истории'
    verbose_name_plural = 'история студента'
    fields = ('event_type', 'date', 'document', 'reason', 'status_reason')


class TransferInline(admin.StackedInline):
    """Inline для переводов студента"""
    model = Transfer
    extra = 1
    verbose_name = 'перевод'
    verbose_name_plural = 'переводы'
    fields = ('university', 'specialty', 'profile')
    show_change_link = True


class TransferStudyFormInline(admin.TabularInline):
    """Inline для форм обучения перевода"""
    model = TransferStudyForm
    extra = 1
    verbose_name = 'форма обучения'
    verbose_name_plural = 'формы обучения'



@admin.register(Student)
class StudentAdmin(ModelAdmin):
    list_display = ('last_name', 'first_name', 'patronymic', 'snils')
    search_fields = ('last_name', 'first_name', 'patronymic', 'snils')
    
    inlines = [
        StudentCitizenshipInline,
        StudentHistoryInline,
        TransferInline,
    ]

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        # Подменяем текстовое поле на красивый мультиселект от Unfold
        form.base_fields['languages'] = forms.MultipleChoiceField(
            choices=Student.Language.choices,
            widget=UnfoldAdminSelectMultipleWidget,
            label='Языки владения',
            required=False
        )
        return form

@admin.register(Citizenship)
class CitizenshipAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(EventType)
class EventTypeAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(StudentHistory)
class StudentHistoryAdmin(ModelAdmin):
    list_display = ('student', 'event_type', 'date', 'status_reason')
    list_filter = ('event_type', 'date', 'status_reason')
    search_fields = ('student__last_name', 'student__first_name', 'document', 'reason')
    date_hierarchy = 'date'


@admin.register(University)
class UniversityAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(Transfer)
class TransferAdmin(ModelAdmin):
    list_display = ('student', 'university', 'specialty', 'profile')
    list_filter = ('university',)
    search_fields = ('student__last_name', 'student__first_name', 'profile')
    inlines = [TransferStudyFormInline]
