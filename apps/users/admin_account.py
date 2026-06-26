from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.formats import localize
from django.views.decorators.http import require_http_methods

from apps.users.forms import MyAccountForm

User = get_user_model()


@require_http_methods(['GET', 'POST'])
def my_account_view(request):
    """Страница «Аккаунт» — просмотр и редактирование своих данных."""
    user = request.user
    form = MyAccountForm(request.POST or None, instance=user)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Данные аккаунта сохранены.')
        return redirect('admin_account')

    readonly_fields = (
        {'label': 'Логин', 'value': user.username},
        {'label': 'Роль', 'value': user.get_role_display()},
        {
            'label': 'ID факультета',
            'value': user.faculty_id if user.faculty_id is not None else '—',
        },
        {
            'label': 'Статус пароля',
            'value': (
                'Временный (требуется смена)'
                if user.is_temporary_password
                else 'Постоянный'
            ),
        },
        {
            'label': 'Последний вход',
            'value': localize(user.last_login) if user.last_login else '—',
        },
        {
            'label': 'Дата регистрации',
            'value': localize(user.date_joined) if user.date_joined else '—',
        },
    )

    context = {
        **admin.site.each_context(request),
        'form': form,
        'title': 'Аккаунт',
        'readonly_fields': readonly_fields,
        'password_change_url': reverse('admin:password_change'),
        'opts': User._meta,
    }
    return render(request, 'admin/users/my_account.html', context)
