import re

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.admin_messages import (
    build_copyable_credentials_message,
    build_copy_all_credentials_message,
    format_credentials_copy_text,
)

User = get_user_model()


USERNAME_PATTERN = re.compile(r'^[a-z0-9_]+_\d{3,}$')


class UserCreationTests(TestCase):
    def test_admin_login_is_email(self):
        admin = User.objects.create_admin(
            email='boss@bfu.ru',
            password='AdminPass123!',
        )
        self.assertTrue(admin.is_superuser)
        self.assertFalse(admin.is_temporary_password)
        self.assertEqual(admin.email, 'boss@bfu.ru')
        self.assertEqual(admin.username, 'boss@bfu.ru')

    def test_admin_requires_email(self):
        with self.assertRaises(ValueError):
            User.objects.create_admin(email='', password='X12345678')
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                username='someone',
                email=None,
                password='X12345678',
            )

    def test_provisioned_username_is_word_with_number(self):
        user, username, password = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertTrue(USERNAME_PATTERN.match(username), username)
        self.assertTrue(username.startswith('ivan_ivanov_'))
        self.assertIsNone(user.email)  # email опционален и не задаётся при создании
        self.assertTrue(user.is_temporary_password)
        self.assertTrue(user.check_password(password))

    def test_provisioned_username_is_unique_under_collisions(self):
        first, first_username, _ = User.objects.create_provisioned_user(
            first_name='Иван', last_name='Иванов', role=User.Role.VOTER,
        )
        _, second_username, _ = User.objects.create_provisioned_user(
            first_name='Иван', last_name='Иванов', role=User.Role.VOTER,
        )
        self.assertNotEqual(first_username, second_username)
        self.assertTrue(first_username.startswith('ivan_ivanov_'))
        self.assertTrue(second_username.startswith('ivan_ivanov_'))

    def test_provisioning_only_for_commission_and_voter(self):
        with self.assertRaises(ValueError):
            User.objects.create_provisioned_user(
                first_name='Adam', last_name='Admin', role=User.Role.ADMIN,
            )

    def test_password_is_hashed(self):
        admin = User.objects.create_admin(
            email='hashed@bfu.ru',
            password='Secret123!',
        )
        self.assertNotEqual(admin.password, 'Secret123!')
        self.assertTrue(admin.check_password('Secret123!'))

    def test_provisioned_user_starts_with_temporary_password(self):
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertTrue(user.is_temporary_password)

    def test_superuser_starts_without_temporary_password(self):
        admin = User.objects.create_superuser(
            username='boss@bfu.ru',
            email='boss@bfu.ru',
            password='AdminPass123!',
        )
        self.assertFalse(admin.is_temporary_password)

    def test_change_password_clears_temporary_flag(self):
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Анна',
            last_name='Смирнова',
            role=User.Role.VOTER,
        )
        self.assertTrue(user.is_temporary_password)
        user.change_password('NewSecurePass1!')
        user.refresh_from_db()
        self.assertFalse(user.is_temporary_password)
        self.assertTrue(user.check_password('NewSecurePass1!'))

    def test_change_password_keeps_flag_false_for_permanent_user(self):
        admin = User.objects.create_admin(
            email='perm@bfu.ru',
            password='AdminPass123!',
        )
        self.assertFalse(admin.is_temporary_password)
        admin.change_password('AnotherPass123!')
        admin.refresh_from_db()
        self.assertFalse(admin.is_temporary_password)

    def test_set_temporary_password_sets_flag_true(self):
        admin = User.objects.create_admin(
            email='reset@bfu.ru',
            password='AdminPass123!',
        )
        admin.set_temporary_password('TempPass1234!')
        admin.refresh_from_db()
        self.assertTrue(admin.is_temporary_password)
        self.assertTrue(admin.check_password('TempPass1234!'))

    def test_admin_reset_password_sets_temporary_flag_back_to_true(self):
        """Кнопка «Сгенерировать одноразовый пароль» → is_temporary_password = True."""
        from apps.users.admin import UserAdmin

        user, _, _ = User.objects.create_provisioned_user(
            first_name='Пётр',
            last_name='Петров',
            role=User.Role.VOTER,
        )
        user.change_password('PermanentPass1!')
        self.assertFalse(user.is_temporary_password)

        UserAdmin._reset_password_for(user)
        user.refresh_from_db()
        self.assertTrue(user.is_temporary_password)

    def test_commission_member_is_staff(self):
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Мария',
            last_name='Комиссарова',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_voter_is_not_staff(self):
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Голосующий',
            role=User.Role.VOTER,
        )
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_changing_role_syncs_is_staff(self):
        """Понижение/повышение роли через save() должно перевыставлять is_staff."""
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Анна',
            last_name='Тестовая',
            role=User.Role.VOTER,
        )
        self.assertFalse(user.is_staff)

        user.role = User.Role.COMMISSION_MEMBER
        user.save()
        user.refresh_from_db()
        self.assertTrue(user.is_staff)

        user.role = User.Role.VOTER
        user.save()
        user.refresh_from_db()
        self.assertFalse(user.is_staff)

    def test_update_fields_without_role_does_not_touch_is_staff(self):
        """
        Точечный save(update_fields=[...]) без 'role' не должен дёргать
        is_staff — иначе сломались бы существующие сценарии типа сброса
        пароля (см. UserAdmin._reset_password_for): он сохраняет только
        password и is_temporary_password, и не должен случайно обнулять
        флаг доступа в админку.
        """
        user, _, _ = User.objects.create_provisioned_user(
            first_name='Глеб',
            last_name='Стафф',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertTrue(user.is_staff)

        user.set_password('NewPass1234!')
        user.is_temporary_password = True
        user.save(update_fields=['password', 'is_temporary_password'])
        user.refresh_from_db()
        # is_staff в БД остался прежним — save() не вмешивался,
        # т.к. 'role' не входит в update_fields.
        self.assertTrue(user.is_staff)


@override_settings(ALLOWED_HOSTS=['testserver', '127.0.0.1', 'localhost'])
class UserAdminPasswordChangeTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.provisioned, _, self.provisioned_password = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.assertTrue(self.provisioned.is_staff)

    def test_admin_password_change_clears_temporary_flag(self):
        self.assertTrue(self.provisioned.is_temporary_password)
        self.client.force_login(self.admin)
        url = reverse(
            'admin:auth_user_password_change',
            args=[self.provisioned.pk],
        )
        response = self.client.post(
            url,
            {
                'password1': 'NewPermanentPass1!',
                'password2': 'NewPermanentPass1!',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.provisioned.refresh_from_db()
        self.assertFalse(self.provisioned.is_temporary_password)
        self.assertTrue(
            self.provisioned.check_password('NewPermanentPass1!'),
        )

    def test_own_admin_password_change_skips_old_password_when_temporary(self):
        """/admin/password_change/ — без old_password при is_temporary_password=True."""
        self.client.force_login(self.provisioned)
        response = self.client.post(
            reverse('admin:password_change'),
            {
                'new_password1': 'OwnNewPass1!',
                'new_password2': 'OwnNewPass1!',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.provisioned.refresh_from_db()
        self.assertFalse(self.provisioned.is_temporary_password)
        self.assertTrue(self.provisioned.check_password('OwnNewPass1!'))

    def test_own_admin_password_change_requires_old_password_when_permanent(self):
        self.provisioned.change_password('AlreadySetPass1!')
        self.client.force_login(self.provisioned)
        response = self.client.post(
            reverse('admin:password_change'),
            {
                'new_password1': 'AnotherPass1!',
                'new_password2': 'AnotherPass1!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('old_password', response.context['form'].errors)


class AuthApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_admin(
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

    def _login(self, login_value, password):
        return self.client.post(
            reverse('token_obtain_pair'),
            {'login': login_value, 'password': password},
            format='json',
        )

    def test_admin_logs_in_by_email(self):
        response = self._login('admin@bfu.ru', 'AdminPass123!')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['is_temporary_password'])

    def test_voter_logs_in_by_generated_username(self):
        response = self._login(self.voter_username, self.voter_password)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_temporary_password'])
        self.assertIsNone(response.data['email'])

    def test_temp_password_user_cannot_use_api_until_complete_registration(self):
        self.client.force_authenticate(user=self.voter)
        response = self.client.get(reverse('user-me'))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_complete_registration_password_only_is_enough(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        response = self.client.post(
            reverse('user-complete-registration'),
            {
                'new_password': 'NewSecurePass1!',
                'new_password_confirm': 'NewSecurePass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.voter.refresh_from_db()
        self.assertFalse(self.voter.is_temporary_password)
        self.assertIsNone(self.voter.email)

        relogin = self._login(self.voter_username, 'NewSecurePass1!')
        self.assertEqual(relogin.status_code, status.HTTP_200_OK)
        self.assertFalse(relogin.data['is_temporary_password'])

    def test_legacy_complete_registration_url_clears_temporary_flag(self):
        """Старый путь /api/users/complete-registration/ тоже должен работать."""
        token = self._login(self.voter_username, self.voter_password).data['access']
        response = self.client.post(
            '/api/users/complete-registration/',
            {
                'new_password': 'LegacySecurePass1!',
                'new_password_confirm': 'LegacySecurePass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.voter.refresh_from_db()
        self.assertFalse(self.voter.is_temporary_password)

    def test_complete_registration_with_email_then_login_by_email(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        response = self.client.post(
            reverse('user-complete-registration'),
            {'email': 'petrov@bfu.ru', 'new_password': 'NewSecurePass1!', 'new_password_confirm': 'NewSecurePass1!'},
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.voter.refresh_from_db()
        self.assertEqual(self.voter.email, 'petrov@bfu.ru')

        by_email = self._login('petrov@bfu.ru', 'NewSecurePass1!')
        by_username = self._login(self.voter_username, 'NewSecurePass1!')
        self.assertEqual(by_email.status_code, status.HTTP_200_OK)
        self.assertEqual(by_username.status_code, status.HTTP_200_OK)

    def test_me_endpoint_attaches_email_after_registration(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        self.client.post(
            reverse('user-complete-registration'),
            {
                'new_password': 'NewSecurePass1!',
                'new_password_confirm': 'NewSecurePass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        new_token = self._login(self.voter_username, 'NewSecurePass1!').data['access']

        response = self.client.patch(
            reverse('user-me'),
            {'email': 'petrov.later@bfu.ru'},
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {new_token}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'petrov.later@bfu.ru')

        by_email = self._login('petrov.later@bfu.ru', 'NewSecurePass1!')
        by_username = self._login(self.voter_username, 'NewSecurePass1!')
        self.assertEqual(by_email.status_code, status.HTTP_200_OK)
        self.assertEqual(by_username.status_code, status.HTTP_200_OK)

    def test_complete_registration_blocked_after_first_login(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse('user-complete-registration'),
            {
                'email': 'hacker@bfu.ru',
                'new_password': 'Pwned123!',
                'new_password_confirm': 'Pwned123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, 'admin@bfu.ru')
        self.assertTrue(self.admin.check_password('AdminPass123!'))

    def test_create_provisioned_via_api(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse('user-create-provisioned'),
            {
                'first_name': 'Анна',
                'last_name': 'Смирнова',
                'role': User.Role.COMMISSION_MEMBER,
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['username'].startswith('anna_smirnova_'))
        self.assertIn('temporary_password', response.data)
        self.assertNotIn('email', response.data)

    def test_create_admin_via_api(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse('user-create-admin'),
            {'email': 'newdev@bfu.ru', 'password': 'DevPass12345!'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'newdev@bfu.ru')
        self.assertEqual(response.data['username'], 'newdev@bfu.ru')

    def test_wrong_http_method_returns_405_not_db_error(self):
        """GET на /users/complete-registration/ → 405, без падения в БД."""
        self.client.force_authenticate(user=self.voter)
        response = self.client.get(reverse('user-complete-registration'))
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_change_password_without_old_password_for_temporary_user(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        response = self.client.post(
            reverse('user-change-password'),
            {
                'new_password': 'TempUserNewPass1!',
                'new_password_confirm': 'TempUserNewPass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.voter.refresh_from_db()
        self.assertFalse(self.voter.is_temporary_password)
        self.assertTrue(self.voter.check_password('TempUserNewPass1!'))

    def test_change_password_requires_old_password_for_permanent_user(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        self.client.post(
            reverse('user-complete-registration'),
            {
                'new_password': 'FirstNewPass1!',
                'new_password_confirm': 'FirstNewPass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        access = self._login(self.voter_username, 'FirstNewPass1!').data['access']
        response = self.client.post(
            reverse('user-change-password'),
            {
                'new_password': 'SecondNewPass1!',
                'new_password_confirm': 'SecondNewPass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {access}',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('old_password', response.data)

    def test_change_password_action(self):
        token = self._login(self.voter_username, self.voter_password).data['access']
        self.client.post(
            reverse('user-complete-registration'),
            {
                'new_password': 'FirstNewPass1!',
                'new_password_confirm': 'FirstNewPass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        access = self._login(self.voter_username, 'FirstNewPass1!').data['access']
        response = self.client.post(
            reverse('user-change-password'),
            {
                'old_password': 'FirstNewPass1!',
                'new_password': 'SecondNewPass1!',
                'new_password_confirm': 'SecondNewPass1!',
            },
            format='json',
            HTTP_AUTHORIZATION=f'Bearer {access}',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        relogin = self._login(self.voter_username, 'SecondNewPass1!')
        self.assertEqual(relogin.status_code, status.HTTP_200_OK)


class AdminMyAccountTests(TestCase):
    def setUp(self):
        self.user, _, _ = User.objects.create_provisioned_user(
            first_name='Иван',
            last_name='Иванов',
            role=User.Role.COMMISSION_MEMBER,
        )

    def test_my_account_page_requires_staff(self):
        response = self.client.get(reverse('admin_account'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_my_account_page_shows_profile(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('admin_account'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.username)
        self.assertContains(response, 'Член комиссии')
        self.assertContains(response, 'Временный (требуется смена)')

    def test_my_account_page_updates_email_and_name(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('admin_account'),
            {
                'email': 'ivan.ivanov@bfu.ru',
                'first_name': 'Иван',
                'last_name': 'Петров',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'ivan.ivanov@bfu.ru')
        self.assertEqual(self.user.last_name, 'Петров')

    def test_my_account_rejects_duplicate_email(self):
        User.objects.create_admin(
            email='taken@bfu.ru',
            password='AdminPass123!',
        )
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('admin_account'),
            {
                'email': 'taken@bfu.ru',
                'first_name': 'Иван',
                'last_name': 'Иванов',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'уже используется')


class CopyableCredentialsMessageTests(TestCase):
    def test_build_copyable_credentials_message_includes_clipboard_payload(self):
        html = build_copyable_credentials_message(
            login='ivanov_001',
            password='TempPass1!',
            prefix='Пользователь создан',
        )
        self.assertIn('js-copy-credentials', html)
        self.assertIn('data-copy-text="Login: ivanov_001, Password: TempPass1!"', html)
        self.assertIn('underline', html)
        self.assertIn('Логин: ivanov_001, Пароль: TempPass1!', html)
        self.assertIn('Пользователь создан', html)


class CopyAllCredentialsMessageTests(TestCase):
    def test_format_credentials_copy_text_joins_lines(self):
        copy_text = format_credentials_copy_text(
            [
                ('user_one', 'Pass1'),
                ('user_two', 'Pass2'),
            ],
        )
        self.assertEqual(
            copy_text,
            'Login: user_one, Password: Pass1\nLogin: user_two, Password: Pass2',
        )

    def test_build_copy_all_credentials_message_renders_button(self):
        html = build_copy_all_credentials_message(
            [
                ('user_one', 'Pass1'),
                ('user_two', 'Pass2'),
            ],
        )
        self.assertIn('Скопировать все', html)
        self.assertIn('js-copy-credentials', html)
        self.assertIn('Login: user_one, Password: Pass1', html)
        self.assertIn('Login: user_two, Password: Pass2', html)


class AdminBulkResetCopyAllMessageTests(TestCase):
    def test_bulk_reset_shows_copy_all_button_for_multiple_users(self):
        admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        user_one, username_one, _ = User.objects.create_provisioned_user(
            first_name='Первый',
            last_name='Пользователь',
            role=User.Role.VOTER,
        )
        user_two, username_two, _ = User.objects.create_provisioned_user(
            first_name='Второй',
            last_name='Пользователь',
            role=User.Role.VOTER,
        )
        self.client.force_login(admin_user)
        response = self.client.post(
            reverse('admin:users_user_changelist'),
            {
                'action': 'reset_temporary_password',
                '_selected_action': [user_one.pk, user_two.pk],
                'select_across': '0',
                'index': '0',
            },
        )
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.url)
        self.assertContains(follow, 'Скопировать все')
        self.assertContains(follow, f'Login: {username_one}, Password:')
        self.assertContains(follow, f'Login: {username_two}, Password:')
        self.assertContains(follow, 'js-copy-credentials', count=3)


class AdminUserCreateCopyMessageTests(TestCase):
    def test_create_user_shows_clickable_credentials_message(self):
        admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.client.force_login(admin_user)
        response = self.client.post(
            reverse('admin:users_user_add'),
            {
                'first_name': 'Пётр',
                'last_name': 'Петров',
                'role': User.Role.COMMISSION_MEMBER,
                'faculty_id': '',
            },
        )
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.url)
        self.assertContains(follow, 'js-copy-credentials')
        self.assertContains(follow, 'data-copy-text="Login:')
        self.assertContains(follow, 'Password:')


class AdminResetTempPasswordCopyMessageTests(TestCase):
    def test_reset_temp_password_button_shows_clickable_credentials_message(self):
        admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        user, username, _ = User.objects.create_provisioned_user(
            first_name='Анна',
            last_name='Сидорова',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.client.force_login(admin_user)
        response = self.client.get(
            reverse('admin:users_user_reset_temp_password', args=[user.pk]),
        )
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.url)
        self.assertContains(follow, 'js-copy-credentials')
        self.assertContains(follow, f'data-copy-text="Login: {username}, Password:')
        self.assertContains(follow, 'underline')
        self.assertContains(follow, f'Логин: {username}, Пароль:')


class AdminUserChangePageTests(TestCase):
    def test_changelist_action_bar_uses_confirm_button(self):
        admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse('admin:users_user_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Confirm')
        self.assertContains(response, 'syncActionFromSelect')
        self.assertNotContains(response, '>Run<')

    def test_superuser_change_page_does_not_crash(self):
        """Django 6: format_html без плейсхолдеров падает на странице пользователя."""
        admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.client.force_login(admin_user)
        response = self.client.get(
            reverse('admin:users_user_change', args=[admin_user.pk]),
        )
        self.assertEqual(response.status_code, 200)


class AdminPasswordChangeTests(TestCase):
    def setUp(self):
        self.user, _, self.temp_password = User.objects.create_provisioned_user(
            first_name='Елена',
            last_name='Суперюрова',
            role=User.Role.COMMISSION_MEMBER,
        )

    def test_password_change_form_hides_old_password_when_temporary(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('admin:password_change'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Old password')
        self.assertContains(response, 'старый пароль указывать не нужно')

    def test_password_change_after_admin_reset_skips_old_password(self):
        self.user.change_password('PermanentPass1!')
        self.assertFalse(self.user.is_temporary_password)

        self.user.set_temporary_password('NewTempPass1!')
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('admin:password_change'),
            {
                'new_password1': 'FinalSecurePass1!',
                'new_password2': 'FinalSecurePass1!',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_temporary_password)
        self.assertTrue(self.user.check_password('FinalSecurePass1!'))

    def test_password_change_requires_old_password_when_permanent(self):
        self.user.change_password('PermanentPass1!')
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('admin:password_change'),
            {
                'new_password1': 'AnotherPass1!',
                'new_password2': 'AnotherPass1!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('old_password', response.context['form'].errors)


class CommissionMemberAdminPermissionsTests(TestCase):
    def setUp(self):
        self.commission_member, _, self.temp_password = (
            User.objects.create_provisioned_user(
                first_name='Комиссия',
                last_name='Член',
                role=User.Role.COMMISSION_MEMBER,
            )
        )
        self.commission_member.change_password('CommissionPass1!')
        self.admin_user = User.objects.create_superuser(
            username='admin@bfu.ru',
            email='admin@bfu.ru',
            password='AdminPass123!',
        )
        self.managed_user, self.managed_username, _ = (
            User.objects.create_provisioned_user(
                first_name='Голос',
                last_name='Ующий',
                role=User.Role.VOTER,
            )
        )

    def test_commission_member_can_open_students_and_applications(self):
        self.client.force_login(self.commission_member)
        for url_name in (
            'admin:students_student_changelist',
            'admin:applications_application_changelist',
            'admin:voting_votingsession_changelist',
            'admin:university_faculty_changelist',
        ):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, url_name)

    def test_commission_member_user_changelist_hides_admin_accounts(self):
        self.client.force_login(self.commission_member)
        response = self.client.get(reverse('admin:users_user_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.managed_username)
        self.assertNotContains(response, self.admin_user.username)

    def test_commission_member_cannot_open_admin_user_change_page(self):
        self.client.force_login(self.commission_member)
        response = self.client.get(
            reverse('admin:users_user_change', args=[self.admin_user.pk]),
        )
        self.assertIn(response.status_code, (403, 404, 302))

    def test_commission_member_user_change_hides_password_and_permissions(self):
        self.client.force_login(self.commission_member)
        response = self.client.get(
            reverse('admin:users_user_change', args=[self.managed_user.pk]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'password_summary')
        self.assertNotContains(response, 'Права доступа')
        self.assertNotContains(response, 'is_superuser')
        self.assertContains(response, 'Временный пароль')
        self.assertContains(response, 'Сгенерировать новый одноразовый пароль')

    def test_commission_member_disables_reset_button_for_permanent_password(self):
        self.managed_user.change_password('PermanentPass1!')
        self.client.force_login(self.commission_member)
        response = self.client.get(
            reverse('admin:users_user_change', args=[self.managed_user.pk]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'cursor:not-allowed')
        self.assertNotContains(
            response,
            reverse(
                'admin:users_user_reset_temp_password',
                args=[self.managed_user.pk],
            ),
        )

    def test_commission_member_voting_readonly_models(self):
        self.client.force_login(self.commission_member)
        for url_name in (
            'admin:voting_vote_changelist',
            'admin:voting_sessionstatus_changelist',
        ):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, url_name)
        for url_name in (
            'admin:voting_vote_add',
            'admin:voting_sessionstatus_add',
        ):
            response = self.client.get(reverse(url_name))
            self.assertIn(response.status_code, (403, 302), url_name)

    def test_commission_member_can_change_role_only_for_voters(self):
        peer, peer_username, _ = User.objects.create_provisioned_user(
            first_name='Друг',
            last_name='Комиссия',
            role=User.Role.COMMISSION_MEMBER,
        )
        self.client.force_login(self.commission_member)

        voter_response = self.client.get(
            reverse('admin:users_user_change', args=[self.managed_user.pk]),
        )
        self.assertEqual(voter_response.status_code, 200)
        self.assertContains(voter_response, 'id="id_role"')

        peer_response = self.client.get(
            reverse('admin:users_user_change', args=[peer.pk]),
        )
        self.assertEqual(peer_response.status_code, 200)
        self.assertNotContains(peer_response, 'id="id_role"')
        self.assertContains(peer_response, peer_username)

