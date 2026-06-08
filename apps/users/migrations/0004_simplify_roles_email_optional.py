from django.db import migrations, models

_DEPRECATED_ROLES = ('secretary', 'director', 'mastermind')


def normalize_legacy_roles(apps, schema_editor):
    """
    Шаг 1: Старые роли переводим в voter ДО изменения choices в AlterField,
    иначе база выбросит ошибку несоответствия типов.
    """
    User = apps.get_model('users', 'User')
    User.objects.filter(role__in=_DEPRECATED_ROLES).update(role='voter')


def normalize_legacy_emails(apps, schema_editor):
    """
    Шаг 2: Теперь, когда AlterField уже применился и колонка email в БД 
    официально поддерживает NULL, мы можем безопасно занулить временные почты.
    """
    User = apps.get_model('users', 'User')
    User.objects.filter(email__iendswith='@temporary.bfu.ru').update(email=None)


def noop_backward(apps, schema_editor):
    return None


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_email_login'),
    ]

    operations = [
        # 1. Сначала чистим роли (это безопасно делать на старой структуре)
        migrations.RunPython(normalize_legacy_roles, noop_backward),

        # 2. Переносим AlterField для email наверх! 
        # База данных снимает ограничение NOT NULL и разрешает хранить NULL.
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

        # 3. Вот теперь безопасно зануляем временные email-адреса
        migrations.RunPython(normalize_legacy_emails, noop_backward),

        # Оставшиеся изменения полей (порядок не важен)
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