from django.core.management.base import BaseCommand

from apps.users.models import Role


class Command(BaseCommand):
    help = 'Создаёт базовые роли (голосующий, комиссия, администратор).'

    def handle(self, *args, **options):
        roles = [
            (Role.Code.VOTER, 'Голосующий'),
            (Role.Code.COMMISSION_MEMBER, 'Член переводной комиссии'),
            (Role.Code.ADMIN, 'Администратор'),
        ]
        for code, name in roles:
            _, created = Role.objects.get_or_create(code=code, defaults={'name': name})
            if created:
                self.stdout.write(self.style.SUCCESS(f'Создана роль: {name}'))
            else:
                self.stdout.write(f'Роль уже есть: {name}')
