from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOrUsernameModelBackend(ModelBackend):
    """
    Бэкенд аутентификации, который ищет пользователя сначала по email,
    затем по username. Так Мастермайнд может зайти по реальному email,
    а только что созданный пользователь — по сгенерированному username,
    пока не привяжет свой email через complete-registration.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        login = username or kwargs.get('email') or kwargs.get('login')
        if login is None or password is None:
            return None
        login = login.strip()
        UserModel = get_user_model()
        user = (
            UserModel.objects.filter(email__iexact=login).first()
            or UserModel.objects.filter(username__iexact=login).first()
        )
        if user is None:
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    def get_user(self, user_id):
        UserModel = get_user_model()
        try:
            return UserModel.objects.get(pk=user_id)
        except UserModel.DoesNotExist:
            return None
