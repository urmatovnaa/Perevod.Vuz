from django import forms
from django.contrib.auth import get_user_model
from unfold.widgets import UnfoldAdminTextInputWidget

User = get_user_model()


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
