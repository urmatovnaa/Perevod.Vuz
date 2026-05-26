from django.db import migrations, models


def fill_temporary_emails(apps, schema_editor):
    User = apps.get_model('users', 'User')
    seen = set(
        User.objects.exclude(email='')
        .values_list('email', flat=True)
    )
    seen = {value.lower() for value in seen}
    for user in User.objects.filter(email='').only('id', 'username'):
        candidate = f'{user.username}@temporary.bfu.ru'
        suffix = 1
        while candidate.lower() in seen:
            candidate = f'{user.username}_{suffix}@temporary.bfu.ru'
            suffix += 1
        seen.add(candidate.lower())
        user.email = candidate
        user.save(update_fields=['email'])


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0002_user_must_change_password_alter_user_role'),
    ]

    operations = [
        migrations.RunPython(fill_temporary_emails, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(blank=True, max_length=254, unique=True, verbose_name='Email'),
        ),
        migrations.RenameField(
            model_name='user',
            old_name='must_change_password',
            new_name='is_temporary_password',
        ),
        migrations.AlterField(
            model_name='user',
            name='is_temporary_password',
            field=models.BooleanField(
                default=True,
                help_text='True, пока пользователь не сменил одноразовый пароль и не привязал реальный email.',
                verbose_name='Временный пароль',
            ),
        ),
    ]
