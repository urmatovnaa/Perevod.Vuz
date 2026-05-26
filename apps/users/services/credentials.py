"""Транслит, генерация username, временного email и пароля."""

from __future__ import annotations

import secrets
import string

_TRANSLIT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}

TEMPORARY_EMAIL_DOMAIN = 'temporary.bfu.ru'


def transliterate(value: str) -> str:
    """Кириллица → латиница, прочее (латиница, цифры, _) — как есть."""
    out_chars: list[str] = []
    for ch in value.lower():
        if ch in _TRANSLIT:
            out_chars.append(_TRANSLIT[ch])
        elif ch.isalnum() or ch in '_-':
            out_chars.append(ch)
    return ''.join(out_chars).strip('_-')


def generate_username(first_name: str, last_name: str) -> str:
    """`ivan_ivanov` (или `ivan_ivanov_1` при коллизии)."""
    from apps.users.models import User

    first = transliterate(first_name)
    last = transliterate(last_name)
    base_parts = [part for part in (first, last) if part]
    base = '_'.join(base_parts) or 'user'
    base = base[:140]

    username = base
    suffix = 1
    while User.objects.filter(username=username).exists():
        username = f'{base}_{suffix}'
        suffix += 1
    return username[:150]


def generate_username_from_email(email: str) -> str:
    """Username для админа из локальной части email (с суффиксом при коллизии)."""
    from apps.users.models import User

    local = email.split('@')[0]
    base = transliterate(local) or 'admin'
    base = base[:140]

    username = base
    suffix = 1
    while User.objects.filter(username=username).exists():
        username = f'{base}_{suffix}'
        suffix += 1
    return username[:150]


def generate_temporary_email(username: str) -> str:
    """`<username>@temporary.bfu.ru` — нужно, чтобы email был unique и не пуст."""
    return f'{username}@{TEMPORARY_EMAIL_DOMAIN}'


def make_random_password(length: int = 10) -> str:
    """Случайный пароль (буквы + цифры). Минимальная длина — 8."""
    if length < 8:
        length = 8
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


# Алиас для обратной совместимости со старым именем.
generate_temporary_password = make_random_password
