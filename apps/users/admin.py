from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.users.models import (
    Administrator,
    AdminProfile,
    CommissionMember,
    CommissionMemberProfile,
    Role,
    User,
    Voter,
    VoterProfile,
)


class VoterProfileInline(admin.StackedInline):
    model = VoterProfile
    can_delete = False
    extra = 0
    fk_name = 'user'


class CommissionMemberProfileInline(admin.StackedInline):
    model = CommissionMemberProfile
    can_delete = False
    extra = 0
    fk_name = 'user'


class AdminProfileInline(admin.StackedInline):
    model = AdminProfile
    can_delete = False
    extra = 0
    fk_name = 'user'
    readonly_fields = ('password_changed_at', 'failed_login_attempts', 'locked_until')


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('code', 'name')
    search_fields = ('code', 'name')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'full_name')
    ordering = ('full_name', 'username')

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Персональные данные', {'fields': ('full_name', 'email', 'role')}),
        (
            'Права',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                ),
            },
        ),
        ('Даты', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('username', 'full_name', 'role', 'password1', 'password2'),
            },
        ),
    )


@admin.register(Voter)
class VoterAdmin(UserAdmin):
    inlines = (VoterProfileInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('role', 'voter_profile')


@admin.register(CommissionMember)
class CommissionMemberAdmin(UserAdmin):
    inlines = (CommissionMemberProfileInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('role', 'commission_profile')


@admin.register(Administrator)
class AdministratorAdmin(UserAdmin):
    inlines = (AdminProfileInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('role', 'admin_profile')
