from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'

    def ready(self):
        # Unfold жёстко подставляет AdminOwnPasswordChangeForm и игнорирует
        # admin.site.password_change_form — переопределяем метод целиком.
        from django.contrib import admin
        from django.contrib.auth.views import PasswordChangeView
        from django.urls import reverse

        from apps.users.forms import UserOwnPasswordChangeForm

        def password_change(self, request, extra_context=None):
            url = reverse(f'{self.name}:password_change_done', current_app=self.name)
            defaults = {
                'form_class': UserOwnPasswordChangeForm,
                'success_url': url,
                'extra_context': {**self.each_context(request), **(extra_context or {})},
            }
            if self.password_change_template is not None:
                defaults['template_name'] = self.password_change_template
            request.current_app = self.name
            return PasswordChangeView.as_view(**defaults)(request)

        admin.site.password_change = password_change.__get__(admin.site, type(admin.site))
