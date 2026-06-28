from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    VotingSession,
    VotingMember,
    Vote,
    SessionVacancy,
)
from apps.applications.models import Application


class VotingMemberInline(TabularInline):
    """Inline для голосующих в сессии."""
    model = VotingMember
    extra = 1
    verbose_name = 'Голосующий'
    verbose_name_plural = 'Голосующие в сессии'
    autocomplete_fields = ('user',)
    fields = ('user',)


class SessionVacancyInline(TabularInline):
    model = SessionVacancy
    extra = 1
    verbose_name = 'Вакантное место'
    verbose_name_plural = 'Вакантные места сессии'
    autocomplete_fields = ('potok',)
    fields = ('potok', 'budget_places', 'paid_places')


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
class VotingSessionAdmin(ModelAdmin):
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


@admin.register(VotingMember)
class VotingMemberAdmin(ModelAdmin):
    list_display = ('id', 'voting_session', 'user')
    list_filter = ('voting_session__status',)
    search_fields = ('user__username', 'user__email')
    autocomplete_fields = ('user', 'voting_session')


@admin.register(Vote)
class VoteAdmin(ModelAdmin):
    list_display = ('id', 'application', 'user', 'decision', 'session')
    list_filter = ('decision', 'session__status')
    search_fields = ('application__reg_number', 'user__username', 'user__email')
    list_editable = ('decision',)
    autocomplete_fields = ('user', 'application', 'session', )


@admin.register(SessionVacancy)
class SessionVacancyAdmin(ModelAdmin):
    list_display = ('id', 'voting_session', 'potok', 'budget_places', 'paid_places')
    list_filter = ('voting_session__status',)
    search_fields = ('potok__name',)
    autocomplete_fields = ('voting_session', 'potok')