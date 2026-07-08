from django.contrib import admin
from django.contrib.auth import get_user_model
from django import forms
from django.db import transaction
from django.db.models import Count, Q
from django.contrib import messages
from unfold.admin import TabularInline

from apps.users.admin_permissions import (
    CommissionMemberModelAdmin,
    CommissionMemberReadOnlyModelAdmin,
    is_commission_member,
)

from .models import (
    VotingSession,
    VotingMember,
    Vote,
    SessionVacancy,
)
from apps.applications.models import Application

User = get_user_model()


class VotingMemberInline(TabularInline):
    """Inline для голосующих в сессии."""
    model = VotingMember
    extra = 1
    fk_name = 'voting_session'
    verbose_name = 'Голосующий'
    verbose_name_plural = 'Голосующие в сессии'
    autocomplete_fields = ('user',)
    fields = ('user',)


class SessionVacancyInline(TabularInline):
    """Inline для вакантных мест с автоматическим заполнением при создании."""
    model = SessionVacancy
    extra = 0
    fk_name = 'voting_session'
    verbose_name = 'Вакантное место'
    verbose_name_plural = 'Вакантные места сессии'
    autocomplete_fields = ('potok',)
    # ИСПРАВЛЕНО: Добавлены вычисляемые поля со свободными местами в отображение
    fields = ('potok', 'budget_places', 'paid_places', 'available_budget', 'available_paid')
    readonly_fields = ('available_budget', 'available_paid')
    can_delete = True
    max_num = 30
    
    def available_budget(self, obj):
        """Показывает свободные бюджетные места."""
        if not obj.id or not obj.potok:
            return "-"
        enrolled = Application.objects.filter(
            potok=obj.potok,
            voting_session=obj.voting_session,
            verdict='enroll',  # Используй строковое значение из твоего Verdict
            financial_form='budget'
        ).count()
        available = obj.budget_places - enrolled
        return f"{available} / {obj.budget_places}"
    available_budget.short_description = "Свободно бюджетных"
    
    def available_paid(self, obj):
        """Показывает свободные платные места."""
        if not obj.id or not obj.potok:
            return "-"
        enrolled = Application.objects.filter(
            potok=obj.potok,
            voting_session=obj.voting_session,
            verdict='enroll',
            financial_form='paid'
        ).count()
        available = obj.paid_places - enrolled
        return f"{available} / {obj.paid_places}"
    available_paid.short_description = "Свободно платных"

    def get_formset(self, request, obj=None, **kwargs):
        """
        Переопределяем для динамического добавления initial данных.
        """
        formset = super().get_formset(request, obj, **kwargs)
        
        if obj is None:
            # Находим уникальные потоки по заявлениям в один запрос
            potok_ids = Application.objects.filter(
                voting_session__isnull=True,
                potok__isnull=False
            ).values_list('potok_id', flat=True).distinct()
            
            from apps.university.models import Potok
            potoks = Potok.objects.filter(id__in=potok_ids)
            
            initial_data = [
                {'potok': potok, 'budget_places': 0, 'paid_places': 0}
                for potok in potoks
            ]
            
            # Резервная пустая строка для добавления нового потока вручную
            initial_data.append({'potok': None, 'budget_places': 0, 'paid_places': 0})
            
            class CustomFormSet(formset):
                def __init__(self, *args, **kwargs):
                    kwargs['initial'] = initial_data
                    super().__init__(*args, **kwargs)
                
                def total_form_count(self):
                    return len(initial_data)
            
            return CustomFormSet
        return formset


class ApplicationInline(TabularInline):
    """Inline для заявлений в сессии (отображение результатов)."""
    model = Application
    extra = 0
    verbose_name = 'Заявление'
    verbose_name_plural = 'Заявления в сессии'
    fields = ('reg_number', 'student', 'status')
    readonly_fields = ('reg_number', 'student', 'status')
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(VotingSession)
class VotingSessionAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'date', 'status', 'get_voters_count', 'get_applications_count')
    list_filter = ('status', 'date')
    search_fields = ('date',)
    date_hierarchy = 'date'

    inlines = [
        VotingMemberInline,
        SessionVacancyInline,
        ApplicationInline,  # Добавлен инлайн, чтобы видеть заявления прямо в сессии
    ]

    fieldsets = (
        ('Основная информация', {
            'fields': ('date', 'status')
        }),
    )
    
    def get_voters_count(self, obj):
        return obj.voters.count()
    get_voters_count.short_description = 'Кол-во голосующих'
    
    def get_applications_count(self, obj):
        return obj.session_applications.count()
    get_applications_count.short_description = 'Кол-во заявлений'

    def save_model(self, request, obj, form, change):
        # СОЗДАНИЕ НОВОЙ СЕССИИ
        if not change:
            super().save_model(request, obj, form, change)
            applications = Application.objects.filter(voting_session__isnull=True)
            count = applications.count()
            
            if count > 0:
                applications.update(voting_session=obj)
                self.message_user(
                    request,
                    f'В сессию автоматически привязано {count} заявлений.',
                    messages.SUCCESS
                )
            else:
                self.message_user(
                    request,
                    'Нет свободных заявлений для автоматического добавления.',
                    messages.WARNING
                )
            return

        # ИЗМЕНЕНИЕ СТАТУСА НА "ЗАВЕРШЕНА"
        old_obj = VotingSession.objects.get(pk=obj.pk)
        if old_obj.status != VotingSession.Status.COMPLETED and obj.status == VotingSession.Status.COMPLETED:
            can_complete, errors = obj.can_be_completed()
            
            if not can_complete:
                for error in errors:
                    self.message_user(request, error, messages.ERROR)
                obj.status = old_obj.status
                super().save_model(request, obj, form, change)
                return
            
            with transaction.atomic():
                super().save_model(request, obj, form, change)
                try:
                    from apps.applications.services import calculate_proposed_verdicts
                    proposed = calculate_proposed_verdicts(obj)
                    self.message_user(
                        request,
                        f'Сессия успешно завершена. Предложенные вердикты рассчитаны для {len(proposed)} заявлений.',
                        messages.SUCCESS,
                    )
                except ImportError:
                    self.message_user(request, 'Сессия завершена, но сервис расчета вердиктов не найден.', messages.WARNING)
                return
        
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        """
        ИСПРАВЛЕНО: Убрано дублирующее принудительное создание SessionVacancy через .create(), 
        которое вызывало IntegrityError из-за работы параллельного инлайна SessionVacancyInline.
        """
        super().save_related(request, form, formsets, change)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['available_applications_count'] = Application.objects.filter(
            voting_session__isnull=True
        ).count()
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(VotingMember)
class VotingMemberAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'voting_session', 'user')
    list_filter = ('voting_session__status',)
    search_fields = ('user__username', 'user__email')
    autocomplete_fields = ('user', 'voting_session')


@admin.register(Vote)
class VoteAdmin(CommissionMemberReadOnlyModelAdmin):
    """
    ИСПРАВЛЕНО: Убран list_editable, так как модель наследуется от ReadOnlyModelAdmin.
    Члены комиссии смотрят историю голосов в режиме Read-Only.
    """
    list_display = ('id', 'application', 'user', 'decision', 'session')
    list_filter = ('decision', 'session__status')
    search_fields = ('application__reg_number', 'user__username', 'user__email')
    autocomplete_fields = ('user', 'application', 'session')


@admin.register(SessionVacancy)
class SessionVacancyAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'voting_session', 'potok', 'budget_places', 'paid_places')
    list_filter = ('voting_session__status',)
    search_fields = ('potok__name',)
    autocomplete_fields = ('voting_session', 'potok')