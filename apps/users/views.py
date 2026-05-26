from django.contrib.auth import get_user_model
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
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
    Принимает поле `login` (значение — email ИЛИ сгенерированный username,
    бэкенд EmailOrUsernameModelBackend найдёт и так, и так).

    В ответе — `is_temporary_password`, чтобы фронт перенаправил
    пользователя на страницу завершения регистрации при первом входе.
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


class CompleteRegistrationView(APIView):
    """
    Эндпоинт первого входа: пользователь меняет временный пароль
    (обязательно) и опционально привязывает реальный email.
    Возвращает свежий JWT.

    Доступен только пользователю с is_temporary_password=True — иначе
    через этот эндпоинт можно было бы сменить пароль без old_password
    (обход ChangePasswordSerializer).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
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


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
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


class UserViewSet(ModelViewSet):
    """CRUD пользователей (только для суперпользователя) + два способа создания + `me`."""

    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer
    permission_classes = [IsRegistrationCompleted, IsSuperUser]

    @action(
        detail=False,
        methods=['get', 'patch'],
        url_path='me',
        permission_classes=[IsRegistrationCompleted],
    )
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
        """Роль admin: email + password (фиксированный пароль, не временный)."""
        serializer = StaffAdminCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['post'], url_path='staff-admins')
    def create_staff_admin(self, request):
        return self.create_admin(request)

    @action(detail=False, methods=['post'], url_path='provisioned')
    def create_provisioned(self, request):
        """Имя + фамилия + роль → генерируется username и одноразовый пароль."""
        serializer = ProvisionedUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            serializer.to_representation(user),
            status=status.HTTP_201_CREATED,
        )
