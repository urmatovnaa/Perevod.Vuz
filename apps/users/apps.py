from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'

    def ready(self):
        from django.contrib import admin
        from django.shortcuts import redirect
        from django.urls import reverse

        def index(self, request, extra_context=None):
            return redirect(reverse('admin:users_user_changelist'))

        admin.site.index = index.__get__(admin.site, type(admin.site))
