from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.users.services.password import change_user_password, validate_password_change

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
    """Роль admin: email + пароль. Email — обязателен."""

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
    Создание commission_member / voter Мастермайндом:
    имя + фамилия + роль → генерируется username и одноразовый пароль.
    Email при создании не запрашивается — он опционален и привязывается
    позже самим пользователем.
    """

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(
        choices=[
            (User.Role.COMMISSION_MEMBER, 'Член комиссии'),
            (User.Role.VOTER, 'Голосующий'),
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
                'При первом входе он сменит пароль через '
                'POST /api/v1/users/complete-registration/ (или /api/users/complete-registration/).'
            ),
        }


class CompleteRegistrationSerializer(serializers.Serializer):
    """
    Завершение регистрации после первого входа.

    Обязательно: `new_password` и `new_password_confirm` — без старого пароля.
    Опционально: `email` — пользователь может сразу привязать свой email
    или сделать это позже через `PATCH /api/users/me/`.
    После сохранения сбрасывается `is_temporary_password`.
    """

    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        user = self.context['request'].user
        try:
            validate_password_change(
                user,
                new_password=attrs['new_password'],
                new_password_confirm=attrs['new_password_confirm'],
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, 'message_dict', exc.messages)) from exc
        return attrs

    def validate_email(self, value):
        if not value:
            return value
        normalized = value.strip().lower()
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
        new_email = self.validated_data.get('email')
        if new_email:
            user.email = new_email
        return change_user_password(
            user,
            new_password=self.validated_data['new_password'],
            new_password_confirm=self.validated_data['new_password_confirm'],
            extra_update_fields=['email'] if new_email else None,
        )


class MeSerializer(serializers.ModelSerializer):
    """Профиль текущего пользователя. PATCH — обновить email/имя/фамилию."""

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
        qs = User.objects.filter(email__iexact=normalized).exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Этот email уже используется другим пользователем.',
            )
        return normalized


class ChangePasswordSerializer(serializers.Serializer):
    """
    Смена пароля.

    * is_temporary_password=True → только new_password + new_password_confirm.
    * is_temporary_password=False → old_password + new_password + new_password_confirm.
    """

    old_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        user = self.context['request'].user
        try:
            validate_password_change(
                user,
                new_password=attrs['new_password'],
                new_password_confirm=attrs['new_password_confirm'],
                old_password=attrs.get('old_password'),
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, 'message_dict', exc.messages)) from exc
        return attrs

    def save(self, **kwargs):
        user = self.context['request'].user
        return change_user_password(
            user,
            new_password=self.validated_data['new_password'],
            new_password_confirm=self.validated_data['new_password_confirm'],
            old_password=self.validated_data.get('old_password'),
        )
