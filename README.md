# Perevod

Django-проект. Конфигурация вынесена в `.env`, настройки — в пакете `core`.

## Требования

- Python 3.12+ (проверено на 3.14)
- Git (для клонирования репозитория)

## Быстрый старт

```powershell
# Клонирование (после публикации репозитория)
git clone <url-репозитория>
cd Perevod

# Виртуальное окружение
py -m venv venv
.\venv\Scripts\Activate.ps1

# Зависимости
pip install -r requirements.txt

# Переменные окружения
copy .env.example .env
```

Сгенерируйте `SECRET_KEY` и вставьте в `.env`:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

```powershell
# База данных и запуск
python manage.py migrate
python manage.py runserver
```

Сайт: http://127.0.0.1:8000/

Админка: http://127.0.0.1:8000/admin/ (нужен суперпользователь):

```powershell
python manage.py createsuperuser
```

## Структура проекта

```
Perevod/
├── core/              # настройки, urls, wsgi/asgi
├── manage.py
├── requirements.txt
├── .env.example       # шаблон переменных (коммитится)
└── .env               # локальные секреты (не коммитится)
```

## Переменные окружения

| Переменная       | Описание                          | Пример                    |
|------------------|-----------------------------------|---------------------------|
| `SECRET_KEY`     | Секретный ключ Django             | —                         |
| `DEBUG`          | Режим отладки                     | `True` / `False`          |
| `ALLOWED_HOSTS`  | Разрешённые хосты (через запятую)| `127.0.0.1,localhost`     |
| `DB_ENGINE`      | Движок БД                         | `django.db.backends.sqlite3` |
| `DB_NAME`        | Имя файла SQLite                  | `db.sqlite3`              |
| `LANGUAGE_CODE`  | Язык                              | `en-us`                   |
| `TIME_ZONE`      | Часовой пояс                      | `UTC`                     |

Скопируйте `.env.example` в `.env` и измените значения под своё окружение.

## Полезные команды

```powershell
python manage.py check          # проверка настроек
python manage.py startapp name  # новое приложение
python manage.py makemigrations
python manage.py migrate
```

## Что не попадает в Git

См. `.gitignore`: `.env`, `venv/`, `db.sqlite3`, кэш Python и т.д.

**Не коммитьте** файл `.env` — в нём секреты.
