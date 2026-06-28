from django.contrib.auth import get_user_model
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.users.permissions import IsRegistrationCompleted, IsSuperUser
from apps.users.serializers import (
    ChangePasswordSerializer,
    CompleteRegistrationSerializer,
    MeSerializer,
    ProvisionedUserCreateSerializer,
    StaffAdminCreateSerializer,
    UserSerializer,
)

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Принимает поле `login` (значение — email или сгенерированный username).
    EmailOrUsernameModelBackend разрешит и тот, и другой случай.
    В ответе — `is_temporary_password`, чтобы фронт перенаправил
    пользователя на complete-registration при первом входе.
    """

    username_field = 'login'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['login'] = drf_serializers.CharField(write_only=True)

    def validate(self, attrs):
        data = super().validate(attrs)
        data['is_temporary_password'] = self.user.is_temporary_password
        data['role'] = self.user.role
        data['username'] = self.user.username
        data['email'] = self.user.email
        return data


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class UserViewSet(ModelViewSet):
    """
    CRUD пользователей + actions для регистрации, профиля и смены пароля.

    Матрица прав (см. `get_permissions`):
      - complete-registration / change-password → IsAuthenticated
        (нужно, чтобы пользователь с временным паролем мог их вызвать);
      - me → IsRegistrationCompleted;
      - все остальные (CRUD, admins, provisioned) → IsRegistrationCompleted + IsSuperUser.

    Все эндпоинты живут под управлением DefaultRouter — никакой ручной
    маршрутизации, поэтому коллизия `pk vs action` исключена, а на
    неверный HTTP-метод DRF возвращает 405 без запроса в БД.
    """

    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer

    _TEMP_PASSWORD_ACTIONS = frozenset({'complete_registration', 'change_password'})
    _SELF_ACTIONS = frozenset({'me'})

    def get_permissions(self):
        if self.action is None:
            # Метод не замаплен ни на одно действие — пусть DRF вернёт 405,
            # не блокируя запрос лишней permission-проверкой.
            permission_classes = [IsAuthenticated]
        elif self.action in self._TEMP_PASSWORD_ACTIONS:
            permission_classes = [IsAuthenticated]
        elif self.action in self._SELF_ACTIONS:
            permission_classes = [IsRegistrationCompleted]
        else:
            permission_classes = [IsRegistrationCompleted, IsSuperUser]
        return [permission() for permission in permission_classes]

    @action(detail=False, methods=['post'], url_path='complete-registration')
    def complete_registration(self, request):
        """
        Первый вход: пользователь обязательно меняет временный пароль и
        опционально привязывает реальный email. Возвращает свежий JWT.

        Доступен только пользователю с is_temporary_password=True — иначе
        через этот эндпоинт можно было бы сменить пароль без old_password
        (обход change-password).
        """
        if not request.user.is_temporary_password:
            return Response(
                {'detail': 'Вы уже завершили регистрацию. Доступ запрещён.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CompleteRegistrationSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = TokenObtainPairSerializer.get_token(user)
        return Response(
            {
                'detail': 'Регистрация завершена.',
                'is_temporary_password': user.is_temporary_password,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['post'], url_path='change-password')
    def change_password(self, request):
        """
        Смена пароля.

        Временный пароль: new_password + new_password_confirm (без old_password).
        Постоянный пароль: old_password + new_password + new_password_confirm.
        """
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'detail': 'Пароль успешно изменён.'},
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['get', 'patch'], url_path='me')
    def me(self, request):
        """GET — посмотреть свой профиль; PATCH — обновить email/имя/фамилию."""
        if request.method == 'GET':
            return Response(MeSerializer(request.user).data)

        serializer = MeSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='admins')
    def create_admin(self, request):
        """Создание админа: email + password."""
        serializer = StaffAdminCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['post'], url_path='provisioned')
    def create_provisioned(self, request):
        """Провижининг commission_member / voter — имя + фамилия + роль."""
        serializer = ProvisionedUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            serializer.to_representation(user),
            status=status.HTTP_201_CREATED,
        )
