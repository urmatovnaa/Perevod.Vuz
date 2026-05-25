from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from apps.users.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = ('username', 'email', 'role', 'faculty_id', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Переводная комиссия', {'fields': ('role', 'faculty_id')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Переводная комиссия', {'fields': ('role', 'faculty_id')}),
    )
