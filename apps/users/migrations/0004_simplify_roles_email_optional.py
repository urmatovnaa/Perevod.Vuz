from django.db import migrations, models


_DEPRECATED_ROLES = ('secretary', 'director', 'mastermind')


def normalize_legacy_data(apps, schema_editor):
    """
    Подготовка данных под новые ограничения модели:
      * Старые роли (secretary/director/mastermind) переводим в voter,
        иначе AlterField оставит в БД невалидные с точки зрения choices строки.
      * Временные email вида `*@temporary.bfu.ru`, которые ставила миграция
        0003, больше не нужны — email теперь опционален и хранится как NULL.
    """
    User = apps.get_model('users', 'User')
    User.objects.filter(role__in=_DEPRECATED_ROLES).update(role='voter')
    User.objects.filter(email__iendswith='@temporary.bfu.ru').update(email=None)


def noop_backward(apps, schema_editor):
    return None


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_email_login'),
    ]

    operations = [
        migrations.RunPython(normalize_legacy_data, noop_backward),
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(
                blank=True,
                max_length=254,
                null=True,
                unique=True,
                verbose_name='Email',
            ),
        ),
        migrations.AlterField(
            model_name='user',
            name='faculty_id',
            field=models.PositiveIntegerField(
                blank=True,
                help_text='ForeignKey на university.Faculty подключим позже.',
                null=True,
                verbose_name='ID факультета',
            ),
        ),
        migrations.AlterField(
            model_name='user',
            name='is_temporary_password',
            field=models.BooleanField(
                default=True,
                help_text='True, пока пользователь не сменил одноразовый пароль.',
                verbose_name='Временный пароль',
            ),
        ),
        migrations.AlterField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[
                    ('admin', 'Администратор'),
                    ('commission_member', 'Член комиссии'),
                    ('voter', 'Голосующий'),
                ],
                default='voter',
                max_length=20,
                verbose_name='Роль',
            ),
        ),
    ]
