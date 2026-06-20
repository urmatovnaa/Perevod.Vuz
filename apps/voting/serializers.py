from rest_framework import serializers
from django.db import transaction

from .models import (
    SessionStatus, 
    VotingSession, 
    Vote,
    SessionApplication,
    SessionVoter,
)
from apps.users.models import User
from apps.applications.models import Application


class SessionStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = SessionStatus
        fields = '__all__'


class SessionApplicationSerializer(serializers.ModelSerializer):
    """Сериализатор для промежуточной таблицы заявлений."""
    application_number = serializers.CharField(source='application.reg_number', read_only=True)
    student_name = serializers.SerializerMethodField()
    
    class Meta:
        model = SessionApplication
        fields = (
            'id',
            'session',
            'application',
            'application_number',
            'student_name',
        )
    
    def get_student_name(self, obj):
        student = obj.application.student
        return f"{student.last_name} {student.first_name}"


class SessionApplicationCreateSerializer(serializers.Serializer):
    """Сериализатор для создания заявлений в сессии (вложенный)."""
    application = serializers.PrimaryKeyRelatedField(
        queryset=Application.objects.all()
    )


class SessionVoterSerializer(serializers.ModelSerializer):
    """Сериализатор для промежуточной таблицы голосующих."""
    username = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = SessionVoter
        fields = (
            'id',
            'session',
            'user',
            'username',
            'full_name',
        )
    
    def get_full_name(self, obj):
        return f"{obj.user.last_name} {obj.user.first_name}"


class VotingSessionSerializer(serializers.ModelSerializer):
    status_name = serializers.CharField(source='status.name', read_only=True)

    session_applications = SessionApplicationCreateSerializer(
        many=True,
        required=False,
        write_only=True,
        help_text='Список заявлений в сессии'
    )
    voters = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=['voter', 'admin']),
        many=True,
        required=False,
        write_only=True,
    )
    
    # Для чтения используем промежуточные таблицы
    applications_details = serializers.SerializerMethodField()
    voters_details = serializers.SerializerMethodField()
    
    applications_count = serializers.SerializerMethodField()
    voters_count = serializers.SerializerMethodField()
    total_votes_count = serializers.SerializerMethodField()
    is_voting_completed = serializers.SerializerMethodField()
    
    class Meta:
        model = VotingSession
        fields = '__all__'

    def get_applications_details(self, obj):
        """Возвращает детальную информацию о заявлениях в сессии."""
        session_apps = obj.session_applications.all().select_related('application', 'application__student')
        return SessionApplicationSerializer(session_apps, many=True).data
    
    def get_voters_details(self, obj):
        """Возвращает детальную информацию о голосующих в сессии."""
        session_voters = obj.session_voters.all().select_related('user')
        return SessionVoterSerializer(session_voters, many=True).data
    
    def get_applications_count(self, obj):
        return obj.applications.count()
    
    def get_voters_count(self, obj):
        return obj.voters.count()
    
    def get_total_votes_count(self, obj):
        return obj.votes.count()
    
    def get_is_voting_completed(self, obj):
        """Проверяет, завершено ли голосование по всем заявлениям."""
        if obj.voters.count() == 0:
            return False
        total_votes_needed = obj.applications.count() * obj.voters.count()
        return obj.votes.count() >= total_votes_needed
    
    def create(self, validated_data):
        """Создание сессии с заполнением промежуточных таблиц."""
        applications_data = validated_data.pop('applications', [])
        voters_data = validated_data.pop('voters', [])
        
        session = VotingSession.objects.create(**validated_data)
        
        for app_data in session_applications_data:
            SessionApplication.objects.create(
                session=session,
                application=app_data['application']
            )
        
        # Создаем записи в SessionVoter
        for voter in session_voters_data:
            SessionVoter.objects.create(
                session=session,
                user=voter
            )
        
        return session
    
    def update(self, instance, validated_data):
        """Обновление сессии."""
        applications_data = validated_data.pop('applications', None)
        voters_data = validated_data.pop('voters', None)
        
        # Обновляем основные поля
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
       # Обновляем заявления
        if session_applications_data is not None:
            instance.session_applications.all().delete()
            for app_data in session_applications_data:
                SessionApplication.objects.create(
                    session=instance,
                    application=app_data['application']
                )
        
        # Обновляем голосующих
        if session_voters_data is not None:
            instance.session_voters.all().delete()
            for voter in session_voters_data:
                SessionVoter.objects.create(
                    session=instance,
                    user=voter
                ) 
        
        return instance



class VoteSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField((source='user.username', read_only=True)
    decision_display = serializers.SerializerMethodField()
    application_number = serializers.CharField(source='application.reg_number', read_only=True)
    session_protocol = serializers.CharField(source='session.protocol_number', read_only=True)
    
    class Meta:
        model = Vote
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'user')
    
    def get_decision_display(self, obj):
        return 'За' if obj.decision else 'Против'
    
    def validate(self, data):
        session = data.get('session')
        application = data.get('application')
        user = data.get('user')
        
        # Проверка: сессия должна существовать
        if not session:
            raise serializers.ValidationError('Необходимо указать сессию голосования')
        
        # Проверка: заявление должно быть в сессии
        if session and application:
            if not session.applications.filter(id=application.id).exists():
                raise serializers.ValidationError(
                    f'Заявление {application.reg_number} не включено в эту сессию'
                )
        
        # Проверка: голосующий должен быть в сессии
        if session and user:
            if not session.voters.filter(id=user.id).exists():
                raise serializers.ValidationError(
                    f'Пользователь {user.username} не включен в эту сессию'
                )
        
        # Проверка: дублирование голоса
        if session and application and user:
            if Vote.objects.filter(
                session=session,
                application=application,
                user=user
            ).exists():
                raise serializers.ValidationError('Вы уже оставили свой голос по этой заявке')
        
        return data


class VoteCreateSerializer(VoteSerializer):
    """Сериализатор для создания голоса (без user в теле запроса)."""
    
    class Meta(VoteSerializer.Meta):
        fields = (
            'id',
            'session',
            'application',
            'decision',
            'created_at',
        )
        read_only_fields = ('id', 'created_at')
