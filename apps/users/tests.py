from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.services.credentials import TEMPORARY_EMAIL_DOMAIN

User = get_user_model()


class UserCreationTests(TestCase):
    def test_admin_login_is_email(self):
        admin = User.objects.create_superuser(
            email='boss@bfu.ru',
            password='AdminPass123!',
        )
        self.assertTrue(admin.is_superuser)
        self.assertFalse(admin.is_temporary_password)
        self.assertEqual(admin.email, 'boss@bfu.ru')

    def test_provisioned_user_has_generated_credentials_and_temporary_email(self):
        user, username, password = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertEqual(username, 'ivan_ivanov')
        self.assertEqual(user.email, f'ivan_ivanov@{TEMPORARY_EMAIL_DOMAIN}')
        self.assertTrue(user.is_temporary_password)
        self.assertTrue(user.check_password(password))

    def test_provisioned_username_collisions_get_suffix(self):
        first, _, _ = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.VOTER,
        )
        _, second_username, _ = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.VOTER,
        )
        self.assertEqual(first.username, 'ivan_ivanov')
        self.assertEqual(second_username, 'ivan_ivanov_1')

    def test_password_is_hashed(self):
        admin = User.objects.create_superuser(
            email='hashed@bfu.ru',
            password='Secret123!',
        )
        self.assertNotEqual(admin.password, 'Secret123!')
        self.assertTrue(admin.check_password('Secret123!'))


class AuthApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.voter, self.voter_username, self.voter_password = (
            User.objects.create_provisioned_user(
                first_name='Пётр',
                last_name='Петров',
                role=User.Role.VOTER,
            )
        )

    def _login(self, email_or_username, password):
        return self.client.post(
            reverse('token_obtain_pair'),
            {'email': email_or_username, 'password': password},
            format='json',
        )

    def test_admin_logs_in_by_email(self):
        response = self._login('admin@bfu.ru', 'AdminPass123!')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['is_temporary_password'])

    def test_provisioned_logs_in_by_generated_username(self):
        response = self._login(self.voter_username, self.voter_password)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_temporary_password'])

    def test_complete_registration_flow(self):
        token_response = self._login(self.voter_username, self.voter_password)
        access = token_response.data['access']

        response = self.client.post(
            reverse('complete-registration'),
            {'email': 'petrov@bfu.ru', 'new_password': 'NewSecurePass1!'},
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {access}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.voter.refresh_from_db()
        self.assertFalse(self.voter.is_temporary_password)
        self.assertEqual(self.voter.email, 'petrov@bfu.ru')

        relogin = self._login('petrov@bfu.ru', 'NewSecurePass1!')
        self.assertEqual(relogin.status_code, status.HTTP_200_OK)
        self.assertFalse(relogin.data['is_temporary_password'])

    def test_complete_registration_blocked_after_first_login(self):
        """Пользователь с постоянным паролем не может перезаписать email/пароль
        через complete-registration."""
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse('complete-registration'),
            {'email': 'hacker@bfu.ru', 'new_password': 'Pwned123!'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, 'admin@bfu.ru')
        self.assertTrue(self.admin.check_password('AdminPass123!'))

    def test_complete_registration_rejects_temporary_email(self):
        token_response = self._login(self.voter_username, self.voter_password)
        access = token_response.data['access']

        response = self.client.post(
            reverse('complete-registration'),
            {
                'email': f'leak@{TEMPORARY_EMAIL_DOMAIN}',
                'new_password': 'NewSecurePass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {access}',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_provisioned_via_api(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            '/api/users/provisioned/',
            {
                'first_name': 'Анна',
                'last_name': 'Смирнова',
                'role': User.Role.COMMISSION_MEMBER,
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['username'], 'anna_smirnova')
        self.assertIn('temporary_password', response.data)
        self.assertNotIn('email', response.data)

    def test_create_admin_via_api(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            '/api/users/admins/',
            {'email': 'newdev@bfu.ru', 'password': 'DevPass12345!'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'newdev@bfu.ru')
