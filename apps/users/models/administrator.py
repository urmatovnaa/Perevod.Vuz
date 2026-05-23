"""
Прокси-модель «Администратор» (Administrator)
=============================================

СТРУКТУРА УЧЁТНОЙ ЗАПИСИ АДМИНА
-------------------------------
В БД одна строка на человека — таблица users_user (модель User):
  • username  — логин
  • password  — хэш пароля (Django, не храним plaintext)
  • full_name — ФИО
  • role_id   — FK на users_role, для админа code='admin'
  • is_staff  — доступ в Django Admin / служебные интерфейсы
  • is_superuser — полный обход всех прав Django (опасно, выдавать редко)

Дополнительно — таблица users_adminprofile (OneToOne к User):
  • Политика пароля, блокировка после перебора, аудит «кто создал».
  • has_django_superuser_access — явная метка «технический superuser».

Прокси Administrator не создаёт отдельную таблицу: это тот же User,
отфильтрованный по role=admin. Удобно в админке и в коде:
  Administrator.objects.all()  # только админы

ДВА УРОВНЯ ДОСТУПА (рекомендация по безопасности)
-------------------------------------------------
1) Штатный администратор (оператор переводной комиссии / ИТ)
   • Создание: User.objects.create_admin(...)
   • is_staff=True, is_superuser=False
   • Права в API и на данные — позже через Django groups / DRF permissions.
   • Не может произвольно менять всё в системе, как superuser.

2) Технический superuser (break-glass, первичная настройка)
   • Создание: manage.py createsuperuser
     или create_admin(..., grant_superuser_access=True, password='...')
   • is_staff=True, is_superuser=True
   • AdminProfile.has_django_superuser_access=True
   • Только узкий круг; пароль задаётся явно, не автогенерируется.

СВЯЗЬ С ДРУГИМИ РОЛЯМИ
----------------------
  Role (справочник)     User (общая учётка)     Профиль OneToOne
  ─────────────────     ───────────────────     ──────────────────
  voter                 + VoterProfile
  commission_member     + CommissionMemberProfile
  admin                 + AdminProfile

У одного User ровно одна роль и один тип профиля (не смешиваем голосующего и админа).

БУДУЩЕЕ
-------
  • При логине: проверять admin_profile.must_change_password, is_locked.
  • После успешного входа: reset_failed_logins(); при смене пароля — mark_password_changed().
  • Права «на всё в приложении» — отдельные permission-классы DRF, не is_superuser.
"""

from django.db import models

from apps.users.models.role import Role
from apps.users.models.user import User


class AdministratorQuerySet(models.QuerySet):
    def with_profile(self):
        return self.select_related('role', 'admin_profile')


class AdministratorManager(models.Manager.from_queryset(AdministratorQuerySet)):
    def get_queryset(self):
        return super().get_queryset().filter(role__code=Role.Code.ADMIN)


class Administrator(User):
    """Прокси: строки users_user с role=admin. См. модульный docstring выше."""

    objects = AdministratorManager()

    class Meta:
        proxy = True
        verbose_name = 'Администратор'
        verbose_name_plural = 'Администраторы'

    def save(self, *args, **kwargs):
        if self.pk is None and not self.role_id:
            self.role = Role.objects.get(code=Role.Code.ADMIN)
        super().save(*args, **kwargs)
