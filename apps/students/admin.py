from django.contrib import admin

<<<<<<< Updated upstream
from unfold.admin import ModelAdmin
=======
from unfold.widgets import UnfoldAdminSelectMultipleWidget  # Импортируем виджет Unfold
from unfold.admin import ModelAdmin, TabularInline
>>>>>>> Stashed changes

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    Transfer,
    University,
    TransferStudyForm,
    StudentLanguage,
)


class StudentLanguageInline(TabularInline):
    """Inline для языков студента (аналог StudentCitizenshipInline)"""
    model = StudentLanguage
    extra = 1
    verbose_name = 'язык'
    verbose_name_plural = 'языки'


class StudentCitizenshipInline(TabularInline):
    """Inline для гражданств студента"""
    model = StudentCitizenship
    extra = 1
    verbose_name = 'гражданство'
    verbose_name_plural = 'гражданства'


class StudentHistoryInline(TabularInline):
    """Inline для истории студента"""
    model = StudentHistory
    extra = 1
    verbose_name = 'запись в истории'
    verbose_name_plural = 'история студента'
    fields = ('event_type', 'date', 'document', 'reason', 'status_reason')


class TransferInline(TabularInline):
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
        StudentLanguageInline,
    ]

<<<<<<< Updated upstream

=======
>>>>>>> Stashed changes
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
