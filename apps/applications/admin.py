from django.contrib import admin, messages
from unfold.admin import ModelAdmin, TabularInline

from apps.users.admin_permissions import CommissionMemberModelAdmin
from .models import Application, Benefit, BenefitType, Grades, Transfer


class GradesInline(TabularInline):
    model = Grades
    fk_name = 'application'
    fields = ('count_5', 'count_4', 'count_3', 'count_pass')
    extra = 0
    max_num = 1
    can_delete = False


class TransferInline(TabularInline):
    model = Transfer
    fk_name = 'application'
    fields = ('university', 'specialty', 'profile', 'study_forms')
    extra = 0
    max_num = 1
    can_delete = False


class BenefitInline(TabularInline):
    model = Benefit
    fk_name = 'application'
    fields = ('type', 'text')
    extra = 1


@admin.register(Application)
class ApplicationAdmin(CommissionMemberModelAdmin):
    list_display = (
        'reg_number',
        'student',
        'type_application',
        'financial_form',
        'academic_difference',
        'get_avg_grade',
        'priority',
        'status',
        'verdict',
        'potok',
    )
    
    list_filter = ('type_application', 'financial_form', 'status', 'potok')
    search_fields = ('reg_number', 'student__last_name', 'student__first_name')
    
    list_select_related = ('student', 'potok', 'grades')
    
    inlines = [TransferInline, GradesInline, BenefitInline]

    fieldsets = (
        ('Основная информация', {
            'fields': ('reg_number', 'student', 'type_application', 'financial_form')
        }),
        ('Параметры перевода', {
            'fields': ('academic_difference', 'priority', 'potok', 'status')
        }),
        ('Документы и примечания ПК', {
            'fields': ('minor_documents', 'comm_student')
        }),
        ('Решение комиссии', {
            'fields': ('verdict', 'comm_verdict', 'voting_session'),
        }),
    )

    def get_fieldsets(self, request, obj=None):
        """
        Динамически меняем форму: если заявка ТОЛЬКО создается (obj=None),
        мы полностью скрываем блоки статуса и вердиктов.
        """
        if obj is None:
            return (
                ('Основная информация', {
                    'fields': ('reg_number', 'student', 'type_application', 'financial_form')
                }),
                ('Параметры перевода', {
                    'fields': ('academic_difference', 'priority', 'potok') # Статус скрыт, т.к. проставится автоматом
                }),
                ('Документы и примечания ПК', {
                    'fields': ('minor_documents', 'comm_student')
                }),
            )
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ('verdict', 'comm_verdict', 'voting_session')
        return super().get_readonly_fields(request, obj)

    def save_model(self, request, obj, form, change):
        """
        Автоматика при сохранении: принудительный стартовый статус для новых заявок.
        """
        if not change:
            obj.status = Application.Status.PK_FILLED
        
        super().save_model(request, obj, form, change)

    @admin.display(description='Средний балл')
    def get_avg_grade(self, obj):
        """Безопасный вывод среднего балла из связанной модели Grades."""
        if hasattr(obj, 'grades'):
            return obj.grades.average_grade
        return "-"


@admin.register(BenefitType)
class BenefitTypeAdmin(CommissionMemberModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)es9v