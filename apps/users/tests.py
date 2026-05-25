from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_default_role_is_director(self):
        user = User.objects.create_user(
            username='director1',
            password='pass12345',
        )
        self.assertEqual(user.role, User.Role.DIRECTOR)

    def test_password_is_hashed(self):
        user = User.objects.create_user(
            username='user1',
            password='plain-secret',
        )
        self.assertNotEqual(user.password, 'plain-secret')
        self.assertTrue(user.check_password('plain-secret'))

    def test_superuser_role_is_admin(self):
        user = User.objects.create_superuser(
            username='root',
            password='pass12345',
        )
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_superuser)
