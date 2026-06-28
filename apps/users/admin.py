from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm as DjangoUserChangeForm
from django.contrib.auth.hashers import identify_hasher
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin

from apps.users.admin_messages import (
    add_copyable_all_credentials_message,
    add_copyable_credentials_message,
)
from apps.users.admin_permissions import is_commission_member, is_protected_admin_account
from apps.users.forms import UserAdminPasswordChangeForm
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
    * `is_temporary_password` — read-only в форме; значение берётся напрямую
      из поля модели и сбрасывается только при смене пароля.
    * В choices `role` нет ADMIN-роли.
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
    change_password_form = UserAdminPasswordChangeForm

    COMMISSION_MEMBER_FIELDSETS = (
        (None, {
            'fields': (
                'username',
                'email',
                'is_temporary_password',
                'password_actions',
            ),
        }),
        (
            'Личная информация',
            {'fields': ('first_name', 'last_name', 'faculty_id')},
        ),
        (
            'Управление доступом',
            {'fields': ('role',)},
        ),
        ('Даты', {'fields': ('last_login', 'date_joined')}),
    )

    class Media:
        js = ('admin/js/copy_credentials.js',)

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
        'password_actions',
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
                'password_actions',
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
            '⏱ одноразовый (требуется смена)'
            if obj.is_temporary_password
            else '🔒 постоянный'
        )
        return f'{status} | {masked}'

    def _can_generate_temp_password(self, request, user):
        if not user or not user.pk or is_protected_admin_account(user):
            return False
        if request.user.is_superuser:
            return True
        if is_commission_member(request):
            return user.is_temporary_password
        return True

    def _commission_member_can_manage_user(self, user):
        return user is not None and not is_protected_admin_account(user)

    def _commission_member_can_change_role(self, user):
        return user is not None and user.role == User.Role.VOTER

    def get_fieldsets(self, request, obj=None):
        if is_commission_member(request):
            if obj is None:
                return self.add_fieldsets
            fieldsets = list(self.COMMISSION_MEMBER_FIELDSETS)
            if not self._commission_member_can_change_role(obj):
                fieldsets = [
                    fieldset
                    for fieldset in fieldsets
                    if fieldset[0] != 'Управление доступом'
                ]
            return fieldsets
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = super().get_readonly_fields(request, obj)
        if is_commission_member(request) and obj is not None:
            readonly_fields = (
                *readonly_fields,
                'username',
                'email',
                'first_name',
                'last_name',
                'faculty_id',
            )
            if not self._commission_member_can_change_role(obj):
                readonly_fields = (*readonly_fields, 'role')
        return tuple(dict.fromkeys(readonly_fields))

    def has_module_permission(self, request):
        if is_commission_member(request):
            return True
        return super().has_module_permission(request)

    def has_add_permission(self, request):
        if is_commission_member(request):
            return True
        return super().has_add_permission(request)

    def has_view_permission(self, request, obj=None):
        if is_commission_member(request):
            if obj is None:
                return True
            return self._commission_member_can_manage_user(obj)
        return super().has_view_permission(request, obj=obj)

    def has_change_permission(self, request, obj=None):
        if is_commission_member(request):
            if obj is None:
                return True
            return self._commission_member_can_manage_user(obj)
        return super().has_change_permission(request, obj=obj)

    def has_delete_permission(self, request, obj=None):
        if is_commission_member(request):
            return False
        return super().has_delete_permission(request, obj=obj)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if is_commission_member(request):
            return queryset.exclude(is_superuser=True).exclude(role=User.Role.ADMIN)
        return queryset

    def get_list_display(self, request):
        if is_commission_member(request):
            return tuple(
                field for field in self.list_display if field != 'is_staff'
            )
        return self.list_display

    def get_list_filter(self, request):
        if is_commission_member(request):
            return tuple(
                field for field in self.list_filter if field != 'is_staff'
            )
        return self.list_filter

    def user_change_password(self, request, id, form_url=''):
        if is_commission_member(request):
            messages.error(
                request,
                'Недостаточно прав для смены пароля через эту форму.',
            )
            return HttpResponseRedirect(reverse('admin:users_user_changelist'))
        return super().user_change_password(request, id, form_url=form_url)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        self._current_request = request
        return super().changeform_view(
            request,
            object_id,
            form_url,
            extra_context=extra_context,
        )

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs.setdefault('form', UserCreationForm)
        return super().get_form(request, obj, **kwargs)

    def save_model(self, request, obj, form, change):
        if change:
            if is_commission_member(request):
                original = User.objects.get(pk=obj.pk)
                if not self._commission_member_can_change_role(original):
                    obj.role = original.role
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
        add_copyable_credentials_message(
            request,
            login=generated_username,
            password=plain_password,
            prefix=(
                f'Пользователь {full_name} успешно создан! '
                f'Передайте ему временные данные для входа —'
            ),
        )

    def save_related(self, request, form, formsets, change):
        if change:
            super().save_related(request, form, formsets, change)

    def response_add(self, request, obj, post_url_continue=None):
        """
        Подавляем стандартное "The X was added successfully" от Django:
        у нас уже есть своё содержательное сообщение с логином и
        одноразовым паролем, добавленное в save_model. Второе сообщение
        в плашке только перегружает интерфейс.
        """
        original_message_user = self.message_user
        self.message_user = lambda *args, **kwargs: None
        try:
            return super().response_add(request, obj, post_url_continue)
        finally:
            self.message_user = original_message_user

    @staticmethod
    def _reset_password_for(user):
        """
        Генерирует и сохраняет новый одноразовый пароль.

        Всегда выставляет is_temporary_password = True — даже если пользователь
        ранее уже сменил пароль и флаг был False.
        Возвращает plain-текст (живёт только в RAM ответа).
        """
        plain = make_random_password(length=10)
        user.set_temporary_password(plain)
        return plain

    @admin.action(description='Сгенерировать новый одноразовый пароль')
    def reset_temporary_password(self, request, queryset):
        """
        Массовый сброс пароля из списка пользователей.
        Plain показывается Мастермайнду один раз через flash-сообщение,
        затем существует только в виде хеша. Суперпользователей пропускаем.
        """
        generated: list[tuple[str, str]] = []
        warnings_to_show: list[tuple[str, int]] = []

        for user in queryset:
            if user.is_superuser:
                warnings_to_show.append(
                    (
                        f'{user.username}: суперпользователя через этот '
                        f'action не сбрасываем.',
                        messages.WARNING,
                    ),
                )
                continue
            if not self._can_generate_temp_password(request, user):
                warnings_to_show.append(
                    (
                        f'{user.username}: сброс доступен только для '
                        f'пользователей с временным паролем.',
                        messages.WARNING,
                    ),
                )
                continue
            plain = self._reset_password_for(user)
            generated.append((user.username, plain))

        if len(generated) >= 2:
            add_copyable_all_credentials_message(request, generated)

        for username, plain in generated:
            add_copyable_credentials_message(
                request,
                login=username,
                password=plain,
                prefix=(
                    f'{username}: новый временный пароль сгенерирован. '
                    f'Передайте пользователю —'
                ),
            )

        for warning_message, level in warnings_to_show:
            self.message_user(request, warning_message, level=level)

    def get_urls(self):
        """Регистрируем кастомный URL для кнопки сброса пароля прямо в форме."""
        custom = [
            path(
                '<path:object_id>/reset-temp-password/',
                self.admin_site.admin_view(self.reset_temporary_password_view),
                name='users_user_reset_temp_password',
            ),
        ]
        return custom + super().get_urls()

    def reset_temporary_password_view(self, request, object_id):
        """
        Handler кнопки «Сгенерировать новый одноразовый пароль» из формы
        редактирования пользователя. Делает то же самое, что массовый action,
        но для одного юзера, и редиректит обратно на ту же страницу, чтобы
        Мастермайнд увидел plain-пароль во всплывающем уведомлении.
        """
        change_url = reverse('admin:users_user_change', args=[object_id])
        user = self.get_object(request, object_id)
        if user is None:
            messages.error(request, 'Пользователь не найден.')
            return HttpResponseRedirect(
                reverse('admin:users_user_changelist'),
            )
        if user.is_superuser:
            messages.warning(
                request,
                'Суперпользователю нельзя сбросить пароль через эту кнопку — '
                'воспользуйтесь стандартной формой смены пароля.',
            )
            return HttpResponseRedirect(change_url)
        if not self._can_generate_temp_password(request, user):
            messages.warning(
                request,
                'Сброс доступен только для пользователей с временным паролем.',
            )
            return HttpResponseRedirect(change_url)

        plain = self._reset_password_for(user)
        add_copyable_credentials_message(
            request,
            login=user.username,
            password=plain,
            prefix=(
                f'Новый временный пароль для {user.username} сгенерирован. '
                f'Передайте пользователю —'
            ),
        )
        return HttpResponseRedirect(change_url)

    @admin.display(description='Действия с паролем')
    def password_actions(self, obj):
        """Inline-кнопка под полем `is_temporary_password`."""
        if not obj or not obj.pk:
            return '—'
        request = getattr(self, '_current_request', None)
        if not self._can_generate_temp_password(request, obj):
            return mark_safe(
                '<span style="display:inline-block;padding:6px 14px;'
                'border-radius:6px;background:#4b5563;color:#9ca3af;'
                'font-weight:500;cursor:not-allowed">'
                'Сгенерировать новый одноразовый пароль'
                '</span>',
            )
        url = reverse(
            'admin:users_user_reset_temp_password',
            args=[obj.pk],
        )
        return format_html(
            '<a href="{}" class="button"'
            ' style="display:inline-block;padding:6px 14px;'
            'border-radius:6px;background:#7c3aed;color:#fff;'
            'text-decoration:none;font-weight:500">'
            'Сгенерировать новый одноразовый пароль'
            '</a>',
            url,
        )
