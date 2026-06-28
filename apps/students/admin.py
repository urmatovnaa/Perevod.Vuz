from django import forms
from django.contrib import admin
from unfold.admin import StackedInline, TabularInline
from unfold.widgets import UnfoldAdminSelectMultipleWidget

from apps.users.admin_permissions import CommissionMemberModelAdmin

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
)


class StudentCitizenshipInline(TabularInline):
    """Inline для гражданств студента (в виде компактной таблицы)"""

    model = StudentCitizenship
    fk_name = 'student'
    extra = 1
    verbose_name = "гражданство"
    verbose_name_plural = "гражданства"


class StudentHistoryInline(StackedInline):
    """Inline для истории студента (блоками друг под другом)"""

    model = StudentHistory
    fk_name = 'student'
    extra = 1
    verbose_name = "запись в истории"
    verbose_name_plural = "история студента"
    fields = ("event_type", "date", "document", "reason", "status_reason")


@admin.register(Student)
class StudentAdmin(CommissionMemberModelAdmin):
    list_display = ("last_name", "first_name", "patronymic", "get_snils_display")
    search_fields = ("last_name", "first_name", "patronymic", "snils")
    list_filter = ("languages", "citizenships")

    inlines = [
        StudentCitizenshipInline,
        StudentHistoryInline,
    ]

    @admin.display(description="СНИЛС")
    def get_snils_display(self, obj):
        """Красивое отображение СНИЛС, если он пустой (для иностранцев)"""
        return obj.snils if obj.snils else "❌ Отсутствует (Иностранец)"

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        form.base_fields["languages"] = forms.MultipleChoiceField(
            choices=Student.Language.choices,
            widget=UnfoldAdminSelectMultipleWidget,
            label="Языки владения",
            required=False,
        )
        return form


@admin.register(Citizenship)
class CitizenshipAdmin(CommissionMemberModelAdmin):
    search_fields = ('name',)


@admin.register(EventType)
class EventTypeAdmin(CommissionMemberModelAdmin):
    search_fields = ("name",)