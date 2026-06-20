from django.contrib import admin
from .models import (
    SessionStatus, 
    VotingSession, 
    Vote,
    SessionApplication,
    SessionVoter,
)


class SessionApplicationInline(admin.TabularInline):
    """Inline для заявлений в сессии (аналог StudentCitizenshipInline)."""
    model = SessionApplication
    extra = 1
    verbose_name = 'Заявление'
    verbose_name_plural = 'Заявления в сессии'
    autocomplete_fields = ('application',)
    fields = ('application',)


# ДОБАВЛЯЕМ INLINE для голосующих в сессии
class SessionVoterInline(admin.TabularInline):
    """Inline для голосующих в сессии."""
    model = SessionVoter
    extra = 1
    verbose_name = 'Голосующий'
    verbose_name_plural = 'Голосующие в сессии'
    autocomplete_fields = ('user',)
    fields = ('user',)


@admin.register(SessionStatus)
class SessionStatusAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(VotingSession)
class VotingSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'protocol_number', 'date', 'status')
    list_filter = ('status', 'date')
    search_fields = ('status__name', 'protocol_number',)
    date_hierarchy = 'date'

    inlines = [
        SessionApplicationInline,  # Заявления в сессии
        SessionVoterInline,        # Голосующие в сессии
    ]

    fieldsets = (
        ('Основная информация', {
            'fields': ('protocol_number', 'date', 'status')
        }),
    )


@admin.register(SessionApplication)
class SessionApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'session', 'application')
    search_fields = ('application__reg_number', 'application__student__last_name')
    raw_id_fields = ('application', 'session')


@admin.register(SessionVoter)
class SessionVoterAdmin(admin.ModelAdmin):
    list_display = ('id', 'session', 'user')
    search_fields = ('user__username', 'user__email')
    raw_id_fields = ('user', 'session')


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'session', 'application', 'user', 'decision', 'created_at')
    list_filter = ('decision', 'user__role')
    search_fields = ('application_number', 'user__username', 'user__email')
    list_editable = ('decision',)
    raw_id_fields = ('user', 'application', 'session')
