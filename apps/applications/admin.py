from django.contrib import admin, messages
from unfold.admin import ModelAdmin, TabularInline

from .models import Application, Benefit, BenefitType, Grades


class GradesInline(TabularInline):
    model = Grades
    fields = ('count_5', 'count_4', 'count_3', 'count_pass')
    extra = 0
    max_num = 1
    can_delete = False


class BenefitInline(TabularInline):
    model = Benefit
    fields = ('type', 'text')
    extra = 1


@admin.register(Application)
class ApplicationAdmin(ModelAdmin):
    list_display = (
        'reg_number',
        'student',
        'type_application',
        'financial_form',
        'academic_difference',
        'priority',
        'status',
        'verdict',
        'votes_for',
        'votes_against',
        'is_voting_completed',
        'potok',
    )
    
    list_filter = ('type_application', 'financial_form', 'status', 'potok', 'is_voting_completed')
    search_fields = ('reg_number', 'student__last_name', 'student__first_name')
    inlines = [GradesInline, BenefitInline]

    fieldsets = (
        ('Основная информация', {
            'fields': ('reg_number', 'student', 'type_application', 'financial_form')
        }),
        ('Параметры перевода', {
            'fields': ('academic_difference', 'priority', 'potok')
        }),
        ('Документы и примечания ПК', {
            'fields': ('minor_documents', 'comm_student')
        }),
        ('Результаты голосования', {
            'fields': ('votes_for', 'votes_against', 'is_voting_completed'),
            'classes': ('collapse',),
        }),
        ('Статус и Вердикт комиссии', {
            'fields': ('status', 'verdict', 'comm_verdict'),
        }),
    )

    def get_fieldsets(self, request, obj=None):
        """
        Динамически меняем форму: если заявка ТОЛЬКО создается (obj=None),
        мы полностью скрываем блоки статуса и вердиктов от секретаря.
        """
        if obj is None:
            return (
                ('Основная информация', {
                    'fields': ('reg_number', 'student', 'type_application', 'financial_form')
                }),
                ('Параметры перевода', {
                    'fields': ('academic_difference', 'priority', 'potok')
                }),
                ('Документы и примечания ПК', {
                    'fields': ('minor_documents', 'comm_student')
                }),
            )
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        """
        Если заявка уже создана, мы показываем статус и вердикты, 
        но делаем их readonly для обычных секретарей, чтобы они ничего не подкрутили.
        """
        if obj:
            # Если это Мастермайнд или Админ — они могут менять вердикт руками,
            # а рядовой секретарь (is_superuser=False) — только смотреть.
            if not request.user.is_superuser and getattr(request.user, 'role', None) != 'mastermind':
                return ('status', 'verdict', 'comm_verdict', 'voting_session')
            return ()  # Для админов скрыта только заглушка сессии
        return super().get_readonly_fields(request, obj)

    def save_model(self, request, obj, form, change):
        """
        Автоматика при сохранении:
        Если это новая заявка, принудительно прописываем стартовый статус.
        """
        if not change:  # Если объект создается впервые
            obj.status = Application.Status.PK_FILLED
        
        super().save_model(request, obj, form, change)


@admin.register(BenefitType)
class BenefitTypeAdmin(ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
