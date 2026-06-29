from django.contrib import admin
from django.contrib.auth import get_user_model
from django import forms
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.urls import path
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.utils.html import format_html
from django.forms.models import BaseInlineFormSet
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
    fields = ('potok', 'budget_places', 'paid_places')
    can_delete = True
    max_num = 30
    
    def available_budget(self, obj):
        """Показывает свободные бюджетные места"""
        if not obj.potok:
            return "-"
        enrolled = Application.objects.filter(
            potok=obj.potok,
            voting_session=obj.voting_session,
            verdict=Application.Verdict.ENROLL,
            financial_form=Application.FinancialForm.BUDGET
        ).count()
        available = obj.budget_places - enrolled
        return f"{available} / {obj.budget_places}"
    available_budget.short_description = "Свободно бюджетных"
    
    def available_paid(self, obj):
        """Показывает свободные платные места"""
        if not obj.potok:
            return "-"
        enrolled = Application.objects.filter(
            potok=obj.potok,
            voting_session=obj.voting_session,
            verdict=Application.Verdict.ENROLL,
            financial_form=Application.FinancialForm.PAID
        ).count()
        available = obj.paid_places - enrolled
        return f"{available} / {obj.paid_places}"
    available_paid.short_description = "Свободно платных"

    def get_formset(self, request, obj=None, **kwargs):
        """
        Переопределяем для динамического добавления initial данных.
        """
        formset = super().get_formset(request, obj, **kwargs)
        
        # Если создается новая сессия (obj is None)
        if obj is None:
            # Получаем уникальные потоки из заявлений без сессии
            applications = Application.objects.filter(
                voting_session__isnull=True
            ).select_related('potok')
            
            potoks = {}
            for app in applications:
                if app.potok and app.potok_id not in potoks:
                    potoks[app.potok_id] = app.potok
            
            # Создаем initial данные для каждого потока
            initial_data = []
            for potok in potoks.values():
                initial_data.append({
                    'potok': potok,
                    'budget_places': 0,
                    'paid_places': 0
                })
            
            # Добавляем одну пустую строку для возможности добавить новый поток
            initial_data.append({
                'potok': None,
                'budget_places': 0,
                'paid_places': 0
            })
            
            # Создаем кастомный класс формы с переопределенным __init__
            class CustomFormSet(formset):
                def __init__(self, *args, **kwargs):
                    kwargs['initial'] = initial_data
                    super().__init__(*args, **kwargs)
                
                def total_form_count(self):
                    """Возвращаем количество форм = количество initial данных."""
                    return len(initial_data)
            
            return CustomFormSet
        
        return formset


class ApplicationInline(TabularInline):
    """Inline для заявлений в сессии (через поле voting_session)."""
    model = Application
    extra = 0
    verbose_name = 'Заявление'
    verbose_name_plural = 'Заявления в сессии'
    fields = ('reg_number', 'student', 'status')
    readonly_fields = ('reg_number', 'student', 'status')
    can_delete = False
    max_num = 0
    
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
        """
        При сохранении сессии:
        1. Если создается НОВАЯ сессия - добавляем все заявления без сессии
        2. Если статус меняется на COMPLETED - проверяем голоса и вычисляем вердикты
        """
        #  СОЗДАНИЕ НОВОЙ СЕССИИ 
        if not change:
            # Сначала сохраняем сессию
            super().save_model(request, obj, form, change)
            
            # Добавляем все заявления без сессии
            applications = Application.objects.filter(voting_session__isnull=True)
            count = applications.count()
            
            if count > 0:
                # Массово обновляем заявления
                applications.update(voting_session=obj)
                self.message_user(
                    request,
                    f'В сессию автоматически добавлено {count} заявлений.',
                    messages.SUCCESS
                )
            else:
                self.message_user(
                    request,
                    'Нет заявлений без сессии для добавления.',
                    messages.WARNING
                )
            return

        # ИЗМЕНЕНИЕ СТАТУСА НА "ЗАВЕРШЕНА"
        # Получаем старую сессию из БД
        old_obj = VotingSession.objects.get(pk=obj.pk)
        
        # Проверяем, меняется ли статус на COMPLETED
        if (old_obj.status != VotingSession.Status.COMPLETED and 
            obj.status == VotingSession.Status.COMPLETED):
            
            # Проверяем, можно ли завершить сессию
            can_complete, errors = obj.can_be_completed()
            
            if not can_complete:
                # Если нельзя - показываем ошибки и отменяем изменение статуса
                for error in errors:
                    self.message_user(request, error, messages.ERROR)
                # Возвращаем старый статус
                obj.status = old_obj.status
                # Сохраняем сессию с прежним статусом
                super().save_model(request, obj, form, change)
                return
            
            # Если можно - вычисляем вердикты
            with transaction.atomic():
                # Сохраняем сессию с новым статусом
                super().save_model(request, obj, form, change)
                
                # Вычисляем и проставляем вердикты
                results = obj.calculate_and_set_verdicts()
                
                # Показываем результаты
                if results:
                    self.message_user(
                        request,
                        f'Сессия успешно завершена. Обработано {len(results)} заявлений.',
                        messages.SUCCESS
                    )
                    
                    # Детальные результаты
                    for data in results.values():
                        self.message_user(
                            request,
                            f'📄 Заявление {data["reg_number"]}: {data["verdict"]} '
                            f'(За: {data["votes_for"]}, Против: {data["votes_against"]})',
                            messages.SUCCESS
                        )
                else:
                    self.message_user(
                        request,
                        'Сессия завершена, но нет заявлений для обработки.',
                        messages.WARNING
                    )
                return
        
        # Для всех остальных случаев - обычное сохранение
        super().save_model(request, obj, form, change)

    
    def save_related(self, request, form, formsets, change):
        """
        Сохраняем связанные объекты и создаем вакантные места.
        """
        super().save_related(request, form, formsets, change)
        
        session = form.instance
        
        # Если сессия только создана (не change)
        if not change:
            # Получаем уникальные потоки из заявлений сессии
            applications = session.session_applications.all().select_related('potok')
            potok_ids = set()
            for app in applications:
                if app.potok_id:
                    potok_ids.add(app.potok_id)
            
            # Создаем вакантные места для каждого потока, если их нет
            for potok_id in potok_ids:
                if not SessionVacancy.objects.filter(
                    voting_session=session,
                    potok_id=potok_id
                ).exists():
                    SessionVacancy.objects.create(
                        voting_session=session,
                        potok_id=potok_id,
                        budget_places=0,
                        paid_places=0
                    )
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """
        Добавляем в контекст информацию о заявлениях без сессии.
        """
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
    list_display = ('id', 'application', 'user', 'decision', 'session')
    list_filter = ('decision', 'session__status')
    search_fields = ('application__reg_number', 'user__username', 'user__email')
    list_editable = ('decision',)
    autocomplete_fields = ('user', 'application', 'session', )

    def changelist_view(self, request, extra_context=None):
        original_list_editable = self.list_editable
        if is_commission_member(request):
            self.list_editable = ()
        try:
            return super().changelist_view(request, extra_context=extra_context)
        finally:
            self.list_editable = original_list_editable


@admin.register(SessionVacancy)
class SessionVacancyAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'voting_session', 'potok', 'budget_places', 'paid_places')
    list_filter = ('voting_session__status',)
    search_fields = ('potok__name',)
    autocomplete_fields = ('voting_session', 'potok')