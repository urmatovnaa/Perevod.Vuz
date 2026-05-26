from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin

from apps.users.models import User


class UserCreationForm(forms.ModelForm):
    """
    Форма приглашения сотрудника Мастермайндом.

    Поля паролей и username скрыты — система их сгенерирует сама
    при сохранении (см. UserAdmin.save_model).

    Из choices роли намеренно убран ADMIN: суперпользователи создаются
    отдельно (CLI `createsuperuser` или `POST /api/users/admins/`)
    с явно введёнными email и паролем — это другой UX-флоу.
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
        # Объект НЕ сохраняем здесь — фактическое создание делает
        # UserAdmin.save_model через User.objects.create_provisioned_user.
        instance = super().save(commit=False)
        return instance


class UserChangeForm(forms.ModelForm):
    """
    Форма редактирования существующего пользователя.

    `is_temporary_password` намеренно не входит в редактируемые поля:
    флаг должен сбрасываться только через `/api/users/complete-registration/`,
    когда пользователь реально привязал свой email и задал постоянный пароль.
    Если бы Мастермайнд снял галочку вручную, пользователь застрял бы с
    техническим email вида `*@temporary.bfu.ru`, но без принудительной смены.
    """

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'faculty_id',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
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
    # Флаг показываем, но менять руками нельзя — снимается только при
    # complete-registration.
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
