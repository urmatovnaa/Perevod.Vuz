"""
Генерация логина и одноразового пароля.

Модель пользователя получаем через `get_user_model()` (через
settings.AUTH_USER_MODEL) — здесь нет прямого импорта
`apps.users.models.User`, чтобы код не ломался при подмене модели.
"""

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


def transliterate(value: str) -> str:
    """Кириллица → латиница, прочее (латиница, цифры, `_`, `-`) — как есть."""
    out_chars: list[str] = []
    for ch in value.lower():
        if ch in _TRANSLIT:
            out_chars.append(_TRANSLIT[ch])
        elif ch.isalnum() or ch in '_-':
            out_chars.append(ch)
    return ''.join(out_chars).strip('_-')


def generate_username(
    first_name: str,
    last_name: str,
    *,
    user_model=None,
) -> str:
    """
    Логин формата `имя_фамилия_число` (например `ivan_ivanov_734`).

    Числовой суффикс делает логин непохожим на email и сводит к нулю
    риск коллизий между одноимёнными пользователями. При коллизии
    подбирается другое случайное число.
    """
    if user_model is None:
        from django.contrib.auth import get_user_model

        user_model = get_user_model()

    first = transliterate(first_name)
    last = transliterate(last_name)
    base_parts = [part for part in (first, last) if part]
    base = '_'.join(base_parts) or 'user'
    base = base[:140]

    for _ in range(200):
        suffix = secrets.randbelow(900) + 100  # 100…999
        username = f'{base}_{suffix}'
        if not user_model.objects.filter(username=username).exists():
            return username[:150]

    # Маловероятный fallback: расширяем диапазон, пока не найдём свободный.
    while True:
        suffix = secrets.randbelow(900_000) + 100_000
        username = f'{base}_{suffix}'
        if not user_model.objects.filter(username=username).exists():
            return username[:150]


def make_random_password(length: int = 10) -> str:
    """Случайный пароль (буквы + цифры). Минимум 8 символов."""
    if length < 8:
        length = 8
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


# Алиас для обратной совместимости.
generate_temporary_password = make_random_password
