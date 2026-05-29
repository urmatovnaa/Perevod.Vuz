from django.db import migrations


def grant_staff_to_commission_members(apps, schema_editor):
    """
    Член комиссии теперь получает доступ в Django-админку (is_staff=True).
    Прогоняем уже существующих пользователей: всем `commission_member`
    выставляем флаг, у `voter` — снимаем, чтобы база была консистентна с
    инвариантом из `User.save()`. Админов не трогаем.
    """
    User = apps.get_model('users', 'User')
    User.objects.filter(role='commission_member').update(is_staff=True)
    User.objects.filter(role='voter').update(is_staff=False)


def revoke_staff_from_commission_members(apps, schema_editor):
    User = apps.get_model('users', 'User')
    User.objects.filter(role='commission_member').update(is_staff=False)


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0004_simplify_roles_email_optional'),
    ]

    operations = [
        migrations.RunPython(
            grant_staff_to_commission_members,
            revoke_staff_from_commission_members,
        ),
    ]
