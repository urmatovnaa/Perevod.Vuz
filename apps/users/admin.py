from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm as DjangoUserChangeForm
from django.contrib.auth.hashers import identify_hasher
from unfold.admin import ModelAdmin

from apps.users.services.credentials import make_random_password

User = get_user_model()


class UserCreationForm(forms.ModelForm):
    """
    Форма приглашения сотрудника Мастермайндом.

    Поля паролей и username скрыты — система их сгенерирует сама
    при сохранении (см. UserAdmin.save_model).

    Из choices роли убран ADMIN: суперпользователи создаются отдельно
    (CLI `createsuperuser` или `POST /api/users/admins/`).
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

    * Поле `password` сознательно убрано из Meta.fields — его роль
      выполняет read-only сводка `password_summary` в UserAdmin, а
      собственно смена пароля делается через стандартный admin endpoint
      `/admin/users/user/<pk>/password/` (ссылка от BaseUserAdmin).
    * `is_temporary_password` тоже не в Meta.fields: показывается через
      `UserAdmin.readonly_fields`, чтобы Мастермайнд не мог снять флаг
      руками — сбрасывается только через complete-registration/change-password.
    * В choices `role` нет ADMIN-роли. Если у текущего юзера уже стоит
      ADMIN, его роль закрепляется (`disabled=True`), чтобы Мастермайнд
      не мог понизить админа и Django не принял подменённое значение из POST.
    """

    class Meta(DjangoUserChangeForm.Meta):
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'faculty_id',
            'role',
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
            'last_login',
            'date_joined',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        role_field = self.fields.get('role')
        if role_field is None:
            return
        current_role = getattr(self.instance, 'role', None)
        if current_role == User.Role.ADMIN:
            role_field.disabled = True
        else:
            role_field.choices = [
                (value, label)
                for value, label in role_field.choices
                if value and value != User.Role.ADMIN
            ]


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
    readonly_fields = (
        'password_summary',
        'is_temporary_password',
        'last_login',
        'date_joined',
    )

    actions = ('reset_temporary_password',)

    fieldsets = (
        (None, {
            'fields': (
                'username',
                'email',
                'password_summary',
                'is_temporary_password',
            ),
        }),
        (
            'Личная информация',
            {'fields': ('first_name', 'last_name', 'faculty_id')},
        ),
        (
            'Управление доступом',
            {
                'description': (
                    'Системная роль пользователя. Менять может только админ; '
                    'повысить до администратора через эту форму нельзя.'
                ),
                'fields': ('role',),
            },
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

    @admin.display(description='Пароль')
    def password_summary(self, obj):
        """
        Read-only сводка по паролю.

        Показывает алгоритм хеширования, флаг одноразовости и маску
        захешированного значения. Plain-пароль в БД не хранится — он
        существует только в момент генерации и показывается один раз
        через flash-сообщение.
        """
        if not obj or not obj.password:
            return '— пароль не задан —'
        try:
            hasher = identify_hasher(obj.password)
            algorithm = hasher.algorithm
        except ValueError:
            return 'Хеш в неизвестном формате'

        masked_tail = '•' * 24
        masked = obj.password[:12] + masked_tail
        status = (
            '⏱ временный (одноразовый)'
            if obj.is_temporary_password
            else '🔒 постоянный'
        )
        return f'{algorithm} | {status} | {masked}'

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

    @admin.action(description='Сбросить пароль и показать новый временный')
    def reset_temporary_password(self, request, queryset):
        """
        Безопасный аналог «увидеть пароль» для рассылки: генерирует
        новый одноразовый пароль, сохраняет только хеш, plain показывает
        Мастермайнду один раз через flash-сообщение и тут же забывает.
        Суперпользователей через этот action не трогаем.
        """
        for user in queryset:
            if user.is_superuser:
                self.message_user(
                    request,
                    (
                        f'{user.username}: суперпользователя через этот '
                        f'action не сбрасываем.'
                    ),
                    level=messages.WARNING,
                )
                continue
            plain = make_random_password(length=10)
            user.set_password(plain)
            user.is_temporary_password = True
            user.save(update_fields=['password', 'is_temporary_password'])
            self.message_user(
                request,
                (
                    f'{user.username}: новый временный пароль — {plain}. '
                    'Запомните и передайте пользователю один раз.'
                ),
                level=messages.SUCCESS,
            )
