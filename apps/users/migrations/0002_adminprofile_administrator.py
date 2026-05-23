# AdminProfile + proxy Administrator (см. apps/users/models/administrator.py — описание структуры)

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='AdminProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                (
                    'must_change_password',
                    models.BooleanField(
                        default=True,
                        help_text='После первого входа или сброса пароля администратор должен задать новый пароль.',
                        verbose_name='Требуется смена пароля',
                    ),
                ),
                (
                    'password_changed_at',
                    models.DateTimeField(
                        blank=True,
                        help_text='Для политики ротации пароля в будущем.',
                        null=True,
                        verbose_name='Пароль изменён',
                    ),
                ),
                (
                    'failed_login_attempts',
                    models.PositiveSmallIntegerField(
                        default=0,
                        verbose_name='Неудачных попыток входа',
                    ),
                ),
                (
                    'locked_until',
                    models.DateTimeField(
                        blank=True,
                        help_text='Временная блокировка после перебора пароля.',
                        null=True,
                        verbose_name='Заблокирован до',
                    ),
                ),
                (
                    'has_django_superuser_access',
                    models.BooleanField(
                        default=False,
                        help_text='Только для технического администратора. Не выдавать штатным операторам.',
                        verbose_name='Полный доступ Django (superuser)',
                    ),
                ),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Создан')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Обновлён')),
                (
                    'created_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='provisioned_admins',
                        to=settings.AUTH_USER_MODEL,
                        verbose_name='Создал',
                    ),
                ),
                (
                    'user',
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='admin_profile',
                        to=settings.AUTH_USER_MODEL,
                        verbose_name='Пользователь',
                    ),
                ),
            ],
            options={
                'verbose_name': 'Профиль администратора',
                'verbose_name_plural': 'Профили администраторов',
            },
        ),
        migrations.CreateModel(
            name='Administrator',
            fields=[],
            options={
                'verbose_name': 'Администратор',
                'verbose_name_plural': 'Администраторы',
                'proxy': True,
                'indexes': [],
                'constraints': [],
            },
            bases=('users.user',),
        ),
    ]
