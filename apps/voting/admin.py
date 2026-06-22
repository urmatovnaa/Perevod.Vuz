from django.contrib import admin
from .models import SessionStatus, VotingSession, VotingMember, Vote


@admin.register(SessionStatus)
class SessionStatusAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(VotingSession)
class VotingSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'status')
    list_filter = ('status', 'date')
    search_fields = ('status__name',)
    date_hierarchy = 'date'


@admin.register(VotingMember)
class VotingMemberAdmin(admin.ModelAdmin):
    list_display = ('id', 'voting_session', 'user')
    list_filter = ('voting_session__status', 'voting_session__date')
    search_fields = ('user__username', 'user__email', 'voting_session__date')
    raw_id_fields = ('user',)
    autocomplete_fields = ('voting_session',)


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'application__reg_number', 'user', 'decision')
    list_filter = ('decision', 'user__role')
    search_fields = ('application__reg_number', 'user__username', 'user__email')
    list_editable = ('decision',)
    raw_id_fields = ('user',)
