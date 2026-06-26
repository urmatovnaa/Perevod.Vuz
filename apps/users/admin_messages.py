from django.contrib import messages
from django.utils.html import format_html

_SUCCESS_BOX_CLASSES = (
    'mb-3 px-3 py-2.5 leading-[18px] rounded-default '
    'bg-green-100 text-green-700 dark:bg-green-500/20 dark:text-green-400 '
    'js-copy-credentials cursor-pointer'
)

_CREDENTIALS_CLASSES = 'underline decoration-solid underline-offset-2'

COPY_CREDENTIALS_TAG = 'copy-credentials'


def build_copyable_credentials_message(*, login: str, password: str, prefix: str):
    """
    Flash-сообщение admin: клик по зелёной плашке копирует
    «Login: …, Password: …» в буфер обмена.

    `prefix` — текст до строки с логином и паролем (HTML экранируется).
    """
    credentials_text = f'Логин: {login}, Пароль: {password}'
    copy_text = f'Login: {login}, Password: {password}'
    return format_html(
        '<div class="{}" data-copy-text="{}" '
        'title="Нажмите, чтобы скопировать логин и пароль">'
        '{} <span class="{}">{}</span>'
        '</div>',
        _SUCCESS_BOX_CLASSES,
        copy_text,
        prefix,
        _CREDENTIALS_CLASSES,
        credentials_text,
    )


def add_copyable_credentials_message(request, *, login: str, password: str, prefix: str):
    messages.add_message(
        request,
        messages.SUCCESS,
        build_copyable_credentials_message(
            login=login,
            password=password,
            prefix=prefix,
        ),
        extra_tags=COPY_CREDENTIALS_TAG,
    )
