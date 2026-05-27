from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm as DjangoUserChangeForm
from unfold.admin import ModelAdmin

User = get_user_model()


class UserCreationForm(forms.ModelForm):
    """
    Форма приглашения сотрудника Мастермайндом.

    Поля паролей и username скрыты — система их сгенерирует сама
    при сохранении (см. UserAdmin.save_model).

    Из choices роли убран ADMIN: суперпользователи создаются отдельно
    (CLI `createsuperuser` или `POST /api/users/admins/`) с явно
    введёнными email и паролем.
    """

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'role', 'faculty_id')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = [
            (value, label)
            for value, label in self.fields['role'].choices
            if value and value != User.Role.ADMIN
        ]

    def save(self, commit=True):
        # Объект не сохраняем здесь — фактическое создание делает
        # UserAdmin.save_model через User.objects.create_provisioned_user.
        return super().save(commit=False)


class UserChangeForm(DjangoUserChangeForm):
    """
    Форма редактирования существующего пользователя.

    Наследуется от `django.contrib.auth.forms.UserChangeForm`, чтобы поле
    `password` оставалось `ReadOnlyPasswordHashField`: в админке оно
    показывается как нередактируемый хеш с ссылкой на отдельную форму
    смены пароля. Без этого Unfold отрисовывал бы password как обычный
    `<input type="text">` и хеш можно было бы переписать руками.

    `is_temporary_password` фигурирует в `UserAdmin.readonly_fields` —
    флаг должен сниматься только через `/api/users/complete-registration/`
    или `change-password`.
    """

    class Meta(DjangoUserChangeForm.Meta):
        model = User
        fields = (
            'username',
            'password',
            'email',
            'first_name',
            'last_name',
            'role',
            'faculty_id',
            'is_temporary_password',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
            'last_login',
            'date_joined',
        )


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    add_form = UserCreationForm
    form = UserChangeForm

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'is_temporary_password',
        'faculty_id',
        'is_staff',
        'is_active',
    )
    list_filter = ('role', 'is_temporary_password', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)
    readonly_fields = ('is_temporary_password', 'last_login', 'date_joined')

    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Личная информация', {'fields': ('first_name', 'last_name')}),
        (
            'Переводная комиссия',
            {'fields': ('role', 'faculty_id', 'is_temporary_password')},
        ),
        (
            'Права доступа',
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
            'Приглашение пользователя',
            {
                'classes': ('wide',),
                'description': (
                    'Введите имя, фамилию и роль. Логин и временный пароль '
                    'будут сгенерированы автоматически и показаны в уведомлении.'
                ),
                'fields': ('first_name', 'last_name', 'role', 'faculty_id'),
            },
        ),
    )

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs.setdefault('form', UserCreationForm)
        return super().get_form(request, obj, **kwargs)

    def save_model(self, request, obj, form, change):
        if change:
            super().save_model(request, obj, form, change)
            return

        user, generated_username, plain_password = User.objects.create_provisioned_user(
            first_name=form.cleaned_data['first_name'],
            last_name=form.cleaned_data['last_name'],
            role=form.cleaned_data['role'],
            faculty_id=form.cleaned_data.get('faculty_id'),
        )
        obj.pk = user.pk
        obj.username = user.username
        obj.email = user.email
        obj.is_temporary_password = user.is_temporary_password

        full_name = f'{user.last_name} {user.first_name}'.strip()
        messages.success(
            request,
            (
                f'Пользователь {full_name} успешно создан! '
                f'Передайте ему временные данные для входа — '
                f'Логин: {generated_username}, Пароль: {plain_password}'
            ),
        )

    def save_related(self, request, form, formsets, change):
        if change:
            super().save_related(request, form, formsets, change)
