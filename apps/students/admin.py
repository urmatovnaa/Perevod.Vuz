from django.contrib import admin

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    StudentLanguage,
    Transfer,
    University,
)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('last_name', 'first_name', 'patronymic', 'snils')
    search_fields = ('last_name', 'first_name', 'patronymic', 'snils')


@admin.register(StudentLanguage)
class StudentLanguageAdmin(admin.ModelAdmin):
    list_display = ('student', 'language')
    list_filter = ('language',)


@admin.register(Citizenship)
class CitizenshipAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(StudentCitizenship)
class StudentCitizenshipAdmin(admin.ModelAdmin):
    list_display = ('student', 'citizenship')
    list_filter = ('citizenship',)


@admin.register(EventType)
class EventTypeAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(StudentHistory)
class StudentHistoryAdmin(admin.ModelAdmin):
    list_display = ('student', 'event_type', 'date')
    list_filter = ('event_type', 'date')
    search_fields = ('student__last_name', 'student__first_name', 'document', 'reason')
    date_hierarchy = 'date'


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):
    list_display = ('student', 'university', 'specialty', 'profile', 'study_form')
    list_filter = ('university', 'study_form')
    search_fields = ('student__last_name', 'student__first_name', 'profile')
