from rest_framework import serializers
from django.db import transaction
from django.db.models import Count, Q

from .models import (
    VotingSession,
    VotingMember,
    Vote,
    SessionVacancy,
)
from apps.users.models import User
from apps.applications.models import Application
from apps.university.models import Potok


class SessionVacancySerializer(serializers.ModelSerializer):
    potok_name = serializers.CharField(source='potok.name', read_only=True)
    profile_name = serializers.CharField(source='potok.profile.name', read_only=True)
    
    class Meta:
        model = SessionVacancy
        fields = ['id', 'potok', 'potok_name', 'profile_name', 'budget_places', 'paid_places']


class VotingMemberSerializer(serializers.ModelSerializer):
    """Сериализатор для связи сессия-голосующий."""
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    voting_session_date = serializers.DateField(source='voting_session.date', read_only=True)
    
    class Meta:
        model = VotingMember
        fields = ['id', 'voting_session', 'user', 'user_username', 'user_email', 'voting_session_date']


class VotingSessionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    # Write-only поля для создания/обновления
    voter_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=['commission_member', 'admin']),
        many=True,
        required=False,
        write_only=True,
        source='voters',
    )
    application_ids = serializers.PrimaryKeyRelatedField(
        queryset=Application.objects.filter(voting_session__isnull=True),
        many=True,
        required=False,
        write_only=True,
    )
    vacancies = SessionVacancySerializer(many=True, required=False, write_only=True)
    
    # Read-only поля для детального отображения
    voters_details = serializers.SerializerMethodField()
    applications_details = serializers.SerializerMethodField()
    vacancies_details = serializers.SerializerMethodField()
    voters_count = serializers.SerializerMethodField()
    applications_count = serializers.SerializerMethodField()
    total_votes_count = serializers.SerializerMethodField()
    is_voting_completed = serializers.SerializerMethodField()
    
    class Meta:
        model = VotingSession
        fields = [
            'id', 'date', 'status', 'status_display',
            'voter_ids', 'application_ids', 'vacancies',
            'voters_details', 'applications_details', 'vacancies_details',
            'voters_count', 'applications_count',
            'total_votes_count', 'is_voting_completed',
        ]
    
    def get_voters_details(self, obj):
        """Возвращает детальную информацию о голосующих в сессии."""
        voting_members = obj.voting_members.all().select_related('user')
        return VotingMemberSerializer(voting_members, many=True).data
    
    def get_applications_details(self, obj):
        """Возвращает детальную информацию о заявлениях в сессии."""
        applications = obj.session_applications.all().select_related('student')
        from apps.applications.serializers import ApplicationListSerializer
        return ApplicationListSerializer(applications, many=True).data
    
    def get_vacancies_details(self, obj):
        """Возвращает детальную информацию о вакантных местах сессии."""
        vacancies = obj.vacancies.all().select_related('potok__profile')
        return SessionVacancySerializer(vacancies, many=True).data
    
    def get_voters_count(self, obj):
        return obj.voters.count()
    
    def get_applications_count(self, obj):
        return obj.session_applications.count()
    
    def get_total_votes_count(self, obj):
        return obj.votes.count()
    
    def get_is_voting_completed(self, obj):
        """Проверяет, завершено ли голосование по всем заявлениям."""
        return obj.is_voting_completed()
    
    def create(self, validated_data):
        """Создание сессии с добавлением заявлений и голосующих."""
        voters = validated_data.pop('voters', [])
        application_ids = validated_data.pop('application_ids', [])
        vacancies_data = validated_data.pop('vacancies', [])
        
        with transaction.atomic():
            session = VotingSession.objects.create(**validated_data)
            
            # Добавляем голосующих через VotingMember
            for user in voters:
                VotingMember.objects.create(
                    voting_session=session,
                    user=user
                )
            
            # Добавляем заявления - проставляем им voting_session
            applications = Application.objects.filter(id__in=[app.id for app in application_ids])
            for app in applications:
                app.voting_session = session
                app.save(update_fields=['voting_session'])

            # Добавляем вакантные места
            for vacancy_data in vacancies_data:
                SessionVacancy.objects.create(
                    voting_session=session,
                    **vacancy_data
                )
        
        return session
    
    def update(self, instance, validated_data):
        """Обновление сессии."""
        voters = validated_data.pop('voters', None)
        application_ids = validated_data.pop('application_ids', None)
        vacancies_data = validated_data.pop('vacancies', None)
        
        with transaction.atomic():
            # Обновляем основные поля
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()
            
            # Обновляем голосующих
            if voters is not None:
                instance.voting_members.all().delete()
                for user in voters:
                    VotingMember.objects.create(
                        voting_session=instance,
                        user=user
                    )
            
            # Обновляем заявления
            if application_ids is not None:
                # Сначала сбрасываем voting_session у текущих заявлений сессии
                Application.objects.filter(voting_session=instance).update(voting_session=None)
                # Затем добавляем новые
                applications = Application.objects.filter(id__in=[app.id for app in application_ids])
                for app in applications:
                    app.voting_session = instance
                    app.save(update_fields=['voting_session'])
            
            if vacancies_data is not None:
                instance.vacancies.all().delete()
                for vacancy_data in vacancies_data:
                    SessionVacancy.objects.create(
                        voting_session=instance,
                        **vacancy_data
                    )
        
        return instance


class VoteSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    application_reg_number = serializers.CharField(source='application.reg_number', read_only=True)
    decision_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Vote
        fields = [
            'id', 'session', 'application', 'user',
            'user_username', 'user_email',
            'application_reg_number',
            'decision', 'decision_display',
        ]
        read_only_fields = ['id', 'user']
    
    def get_decision_display(self, obj):
        return 'За' if obj.decision else 'Против'
    
    def validate(self, data):
        session = data.get('session')
        application = data.get('application')
        user = self.context['request'].user if hasattr(self, 'context') else None
        
        if not session:
            raise serializers.ValidationError({'session': 'Необходимо указать сессию голосования'})
        
        if not application:
            raise serializers.ValidationError({'application': 'Необходимо указать заявление'})
        
        # Проверка: заявление должно быть в сессии (проверяем поле voting_session)
        if application.voting_session != session:
            raise serializers.ValidationError(
                f'Заявление {application.reg_number} не включено в эту сессию'
            )
        
        # Проверка: голосующий должен быть в сессии
        if user and not session.voters.filter(id=user.id).exists():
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


class VoteCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания голоса (без user в теле запроса)."""
    
    class Meta:
        model = Vote
        fields = ['id', 'session', 'application', 'decision']
        read_only_fields = ['id', 'created_at']