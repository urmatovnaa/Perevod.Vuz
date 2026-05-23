from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.users.models import Role, User
from apps.users.models.profiles import AdminProfile, VoterProfile
from apps.users.services.auth import (
    AccountLockedError,
    AuthenticationFailedError,
    authenticate_user,
)
from apps.users.validators import validate_user_role_profiles


class RoleProfileValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Role.objects.get_or_create(code=Role.Code.VOTER, defaults={'name': 'Голосующий'})
        Role.objects.get_or_create(code=Role.Code.ADMIN, defaults={'name': 'Администратор'})

    def test_user_cannot_have_voter_and_admin_profiles(self):
        user, _ = User.objects.create_voter('Тест Т.', provisioned=False)
        AdminProfile.objects.create(user=user)
        with self.assertRaises(ValidationError):
            validate_user_role_profiles(user)


class AuthenticateUserTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Role.objects.get_or_create(code=Role.Code.ADMIN, defaults={'name': 'Администратор'})

    def test_wrong_password_raises(self):
        User.objects.create_admin('Админ А.', username='admin_test', password='GoodPass123!')
        with self.assertRaises(AuthenticationFailedError):
            authenticate_user('admin_test', 'wrong')

    def test_locked_admin_raises(self):
        user, _ = User.objects.create_admin(
            'Админ Б.',
            username='admin_locked',
            password='GoodPass123!',
            must_change_password=False,
        )
        profile = user.admin_profile
        profile.failed_login_attempts = AdminProfile.MAX_FAILED_LOGIN_ATTEMPTS
        from django.utils import timezone
        from datetime import timedelta

        profile.locked_until = timezone.now() + timedelta(minutes=30)
        profile.save()
        with self.assertRaises(AccountLockedError):
            authenticate_user('admin_locked', 'GoodPass123!')
