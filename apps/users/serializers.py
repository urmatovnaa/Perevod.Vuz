from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.users.services.credentials import TEMPORARY_EMAIL_DOMAIN

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Чтение и обновление пользователя (без выдачи пароля)."""

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'faculty_id',
            'is_temporary_password',
            'is_active',
            'is_staff',
            'is_superuser',
            'date_joined',
            'last_login',
        )
        read_only_fields = (
            'id',
            'username',
            'is_temporary_password',
            'date_joined',
            'last_login',
            'is_superuser',
        )


class StaffAdminCreateSerializer(serializers.Serializer):
    """Роль admin: email + пароль, постоянный пароль с момента создания."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_email(self, value):
        return value.strip().lower()

    def create(self, validated_data):
        try:
            return User.objects.create_admin(
                email=validated_data['email'],
                password=validated_data['password'],
                first_name=validated_data.get('first_name', ''),
                last_name=validated_data.get('last_name', ''),
            )
        except ValueError as exc:
            raise serializers.ValidationError({'email': str(exc)}) from exc


class ProvisionedUserCreateSerializer(serializers.Serializer):
    """
    API-вариант приглашения: имя + фамилия + роль.
    Возвращает сгенерированный логин и временный пароль один раз.
    """

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(
        choices=[
            (User.Role.COMMISSION_MEMBER, 'Член комиссии'),
            (User.Role.VOTER, 'Голосующий'),
            (User.Role.SECRETARY, 'Секретарь'),
            (User.Role.DIRECTOR, 'Директор'),
            (User.Role.MASTERMIND, 'Мастермайнд'),
        ],
    )
    faculty_id = serializers.IntegerField(required=False, allow_null=True)

    def create(self, validated_data):
        try:
            user, username, temporary_password = User.objects.create_provisioned_user(
                first_name=validated_data['first_name'],
                last_name=validated_data['last_name'],
                role=validated_data['role'],
                faculty_id=validated_data.get('faculty_id'),
            )
        except ValueError as exc:
            raise serializers.ValidationError({'detail': str(exc)}) from exc
        self._generated_username = username
        self._temporary_password = temporary_password
        return user

    def to_representation(self, instance):
        return {
            'id': instance.pk,
            'username': getattr(self, '_generated_username', instance.username),
            'first_name': instance.first_name,
            'last_name': instance.last_name,
            'role': instance.role,
            'is_temporary_password': instance.is_temporary_password,
            'temporary_password': getattr(self, '_temporary_password', None),
            'message': (
                'Передайте логин и одноразовый пароль пользователю один раз. '
                'При первом входе он подтвердит реальный email и задаст постоянный пароль '
                'через /api/users/complete-registration/.'
            ),
        }


class CompleteRegistrationSerializer(serializers.Serializer):
    """
    Завершение регистрации после первого входа.

    Обязательно: `new_password` — пользователь МЕНЯЕТ временный пароль.
    Опционально: `email` — пользователь может сразу привязать свой реальный
    email или сделать это позже через `PATCH /api/users/me/`.
    После сохранения сбрасывается `is_temporary_password`.
    """

    new_password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate_email(self, value):
        if not value:
            return value
        normalized = value.strip().lower()
        if normalized.endswith(f'@{TEMPORARY_EMAIL_DOMAIN}'):
            raise serializers.ValidationError(
                'Нельзя использовать временный email — укажите свой реальный.',
            )
        request = self.context.get('request')
        qs = User.objects.filter(email__iexact=normalized)
        if request and request.user.is_authenticated:
            qs = qs.exclude(pk=request.user.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Этот email уже используется другим пользователем.',
            )
        return normalized

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        update_fields = ['password', 'is_temporary_password']
        new_email = self.validated_data.get('email')
        if new_email:
            user.email = new_email
            update_fields.append('email')
        user.is_temporary_password = False
        user.save(update_fields=update_fields)
        return user


class MeSerializer(serializers.ModelSerializer):
    """
    Профиль текущего пользователя. PATCH — обновить email/имя/фамилию.
    Email можно поменять только на реальный (не `*@temporary.bfu.ru`).
    """

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'faculty_id',
            'is_temporary_password',
        )
        read_only_fields = (
            'id',
            'username',
            'role',
            'faculty_id',
            'is_temporary_password',
        )

    def validate_email(self, value):
        if not value:
            return value
        normalized = value.strip().lower()
        if normalized.endswith(f'@{TEMPORARY_EMAIL_DOMAIN}'):
            raise serializers.ValidationError(
                'Нельзя сохранить временный email как реальный.',
            )
        qs = User.objects.filter(email__iexact=normalized).exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Этот email уже используется другим пользователем.',
            )
        return normalized


class ChangePasswordSerializer(serializers.Serializer):
    """Сменить только пароль (для пользователей, у которых уже привязан реальный email)."""

    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Неверный текущий пароль.')
        return value

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        if user.is_temporary_password:
            user.is_temporary_password = False
            user.save(update_fields=['password', 'is_temporary_password'])
        else:
            user.save(update_fields=['password'])
        return user
