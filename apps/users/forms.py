from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from unfold.forms import AdminOwnPasswordChangeForm as UnfoldAdminOwnPasswordChangeForm
from unfold.forms import AdminPasswordChangeForm as UnfoldAdminPasswordChangeForm
from unfold.widgets import UnfoldAdminTextInputWidget

from apps.users.services.password import change_user_password, validate_password_change

User = get_user_model()

_OWN_FORM_FIELD_MAP = {
    'new_password_confirm': 'new_password2',
    'old_password': 'old_password',
}

_STAFF_FORM_FIELD_MAP = {
    'new_password_confirm': 'password2',
    'old_password': 'old_password',
}


def _apply_validation_errors(form, exc: DjangoValidationError, field_map: dict[str, str]) -> None:
    if hasattr(exc, 'error_dict'):
        for field, messages in exc.error_dict.items():
            form_field = field_map.get(field, field)
            for message in messages:
                form.add_error(form_field, message)
        return
    form.add_error(None, exc)


class UserOwnPasswordChangeForm(UnfoldAdminOwnPasswordChangeForm):
    """
    Смена своего пароля в /admin/password_change/ (Unfold).

    Делегирует правила в apps.users.services.password — те же, что у API.
    """

    def __init__(self, user, *args, **kwargs):
        super().__init__(user, *args, **kwargs)
        if user.is_temporary_password:
            self.fields.pop('old_password', None)

    def clean(self):
        cleaned_data = super().clean()
        if self.errors:
            return cleaned_data

        try:
            validate_password_change(
                self.user,
                new_password=cleaned_data['new_password1'],
                new_password_confirm=cleaned_data['new_password2'],
                old_password=cleaned_data.get('old_password'),
            )
        except DjangoValidationError as exc:
            _apply_validation_errors(self, exc, _OWN_FORM_FIELD_MAP)
        return cleaned_data

    def save(self, commit=True):
        change_user_password(
            self.user,
            new_password=self.cleaned_data['new_password1'],
            new_password_confirm=self.cleaned_data['new_password2'],
            old_password=self.cleaned_data.get('old_password'),
        )
        return self.user


class UserAdminPasswordChangeForm(UnfoldAdminPasswordChangeForm):
    """
    Смена пароля другого пользователя staff-ом в админке.

    Старый пароль не запрашивается — это привилегированная операция.
    """

    def save(self, commit=True):
        change_user_password(
            self.user,
            new_password=self.cleaned_data['password1'],
            new_password_confirm=self.cleaned_data['password2'],
            require_current_password=False,
        )
        return self.user


class MyAccountForm(forms.ModelForm):
    """Редактирование своего профиля в Django admin."""

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')
        widgets = {
            'email': UnfoldAdminTextInputWidget,
            'first_name': UnfoldAdminTextInputWidget,
            'last_name': UnfoldAdminTextInputWidget,
        }
        labels = {
            'email': 'Email',
            'first_name': 'Имя',
            'last_name': 'Фамилия',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = False
        for field_name in ('email', 'first_name', 'last_name'):
            self.fields[field_name].widget.attrs.setdefault(
                'placeholder',
                'Не указано' if field_name == 'email' else '',
            )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email:
            return email
        normalized = email.strip().lower()
        qs = User.objects.filter(email__iexact=normalized).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(
                'Этот email уже используется другим пользователем.',
            )
        return normalized
