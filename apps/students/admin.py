from django.contrib import admin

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


@admin.register(Student)
class StudentAdmin(ModelAdmin):
    list_display = ('last_name', 'first_name', 'patronymic', 'snils')
    search_fields = ('last_name', 'first_name', 'patronymic', 'snils')


@admin.register(Citizenship)
class CitizenshipAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(StudentCitizenship)
class StudentCitizenshipAdmin(ModelAdmin):
    list_display = ('student', 'citizenship')
    list_filter = ('citizenship',)


@admin.register(EventType)
class EventTypeAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(StudentHistory)
class StudentHistoryAdmin(admin.ModelAdmin):
    list_display = ('student', 'event_type', 'date', 'status_reason')
    list_filter = ('event_type', 'date', 'status_reason')
    search_fields = ('student__last_name', 'student__first_name', 'document', 'reason')
    date_hierarchy = 'date'


@admin.register(University)
class UniversityAdmin(ModelAdmin):
    search_fields = ('name',)


@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):
    list_display = ('student', 'university', 'specialty', 'profile')
    list_filter = ('university',)
    search_fields = ('student__last_name', 'student__first_name', 'profile')
    

@admin.register(TransferStudyForm)
class TransferStudyFormAdmin(admin.ModelAdmin):
    list_display = ('transfer', 'study_form')
    list_filter = ('transfer', 'study_form')
    search_fields = ('transfer__student__last_name', 'study_form__name')
