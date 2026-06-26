from django.contrib import admin
from unfold.admin import TabularInline

from apps.users.admin_permissions import (
    CommissionMemberModelAdmin,
    CommissionMemberReadOnlyModelAdmin,
    is_commission_member,
)

from .models import (
    SessionStatus,
    VotingSession,
    VotingMember,
    Vote,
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


@admin.register(SessionStatus)
class SessionStatusAdmin(CommissionMemberReadOnlyModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(VotingSession)
class VotingSessionAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'date', 'status', 'get_voters_count', 'get_applications_count')
    list_filter = ('status', 'date')
    search_fields = ('status__name',)
    date_hierarchy = 'date'

    inlines = [
        VotingMemberInline,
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
class VotingMemberAdmin(CommissionMemberModelAdmin):
    list_display = ('id', 'voting_session', 'user')
    list_filter = ('voting_session__status',)
    search_fields = ('user__username', 'user__email', 'voting_session__date')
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