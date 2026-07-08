from rest_framework import serializers
from django.db import transaction
from django.db.models import Count, Q
from collections import defaultdict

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


class SessionVacancyCreateSerializer(serializers.Serializer):
    """Сериализатор для создания вакантных мест через таблицу."""
    potok_id = serializers.IntegerField()
    potok_name = serializers.CharField(read_only=True)
    budget_places = serializers.IntegerField(min_value=0, default=0)
    paid_places = serializers.IntegerField(min_value=0, default=0)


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
    
    application_ids = serializers.PrimaryKeyRelatedField(
        source='session_applications',
        many=True,
        read_only=True
    )

    voter_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=['commission_member', 'admin']),
        many=True,
        required=False,
        write_only=True,
        source='voters',
    )
    vacancies_table = serializers.ListField(
        child=SessionVacancyCreateSerializer(),
        required=False,
        write_only=True,
        help_text="Таблица вакантных мест: [{'potok_id': 1, 'budget_places': 5, 'paid_places': 3}, ...]"
    )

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
            'voter_ids', 'application_ids', 'vacancies', 'vacancies_table',
            'voters_details', 'applications_details', 'vacancies_details',
            'voters_count', 'applications_count',
            'total_votes_count', 'is_voting_completed',
        ]
    
    def get_voters_details(self, obj):
        voting_members = obj.voting_members.all().select_related('user')
        return VotingMemberSerializer(voting_members, many=True).data
    
    def get_applications_details(self, obj):
        applications = obj.session_applications.all().select_related('student')
        from apps.applications.serializers import ApplicationListSerializer
        return ApplicationListSerializer(applications, many=True).data
    
    def get_vacancies_details(self, obj):
        """
        Возвращает информацию о вакантных местах с учетом занятых.
        ОПТИМИЗИРОВАНО: Запросы N+1 в цикле заменены на агрегацию аннотаций через СУБД.
        """
        vacancies = obj.vacancies.all().select_related('potok__profile').annotate(
            enrolled_b=Count(
                'potok__potok_applications',  
                filter=Q(
                    potok__potok_applications__voting_session=obj,
                    potok__potok_applications__verdict='enroll',
                    potok__potok_applications__financial_form='budget'
                )
            ),
            enrolled_p=Count(
                'potok__potok_applications',
                filter=Q(
                    potok__potok_applications__voting_session=obj,
                    potok__potok_applications__verdict='enroll',
                    potok__potok_applications__financial_form='paid'
                )
            )
        )
        
        data = []
        for vacancy in vacancies:
            data.append({
                'id': vacancy.id,
                'potok': vacancy.potok_id,
                'potok_name': vacancy.potok.name,
                'profile_name': vacancy.potok.profile.name,
                'budget_places': vacancy.budget_places,
                'paid_places': vacancy.paid_places,
                'enrolled_budget': vacancy.enrolled_b,
                'enrolled_paid': vacancy.enrolled_p,
                'available_budget': max(0, vacancy.budget_places - vacancy.enrolled_b),
                'available_paid': max(0, vacancy.paid_places - vacancy.enrolled_p),
            })
        return data
    
    def get_voters_count(self, obj):
        return obj.voters.count()
    
    def get_applications_count(self, obj):
        return obj.session_applications.count()
    
    def get_total_votes_count(self, obj):
        return obj.votes.count()
    
    def get_is_voting_completed(self, obj):
        return obj.is_voting_completed()
    
    def _get_available_applications(self):
        return Application.objects.filter(voting_session__isnull=True).select_related('potok')
    
    def _get_potoks_from_applications(self, applications):
        potok_ids = applications.values_list('potok_id', flat=True).distinct()
        return Potok.objects.filter(id__in=potok_ids)

    def _prepare_vacancies_data(self, potoks, vacancies_table=None):
        if vacancies_table is None:
            return [{'potok': potok, 'budget_places': 0, 'paid_places': 0} for potok in potoks]
        
        vacancies_dict = {
            item.get('potok_id'): {
                'budget_places': item.get('budget_places', 0),
                'paid_places': item.get('paid_places', 0)
            }
            for item in vacancies_table if item.get('potok_id')
        }
        
        result = []
        for potok in potoks:
            vacancy_data = vacancies_dict.get(potok.id, {})
            result.append({
                'potok': potok,
                'budget_places': vacancy_data.get('budget_places', 0),
                'paid_places': vacancy_data.get('paid_places', 0)
            })
        return result

    def create(self, validated_data):
        voters = validated_data.pop('voters', [])
        vacancies_table = validated_data.pop('vacancies_table', None)

        with transaction.atomic():
            session = VotingSession.objects.create(**validated_data)
            applications = self._get_available_applications()
            
            Application.objects.filter(id__in=applications.values_list('id', flat=True)).update(voting_session=session)
            
            potoks = self._get_potoks_from_applications(applications)
            vacancies_data = self._prepare_vacancies_data(potoks, vacancies_table)
            
            for vacancy_data in vacancies_data:
                SessionVacancy.objects.create(
                    voting_session=session,
                    potok=vacancy_data['potok'],
                    budget_places=vacancy_data['budget_places'],
                    paid_places=vacancy_data['paid_places']
                )

            for user in voters:
                VotingMember.objects.create(voting_session=session, user=user)

        return session
    
    def update(self, instance, validated_data):
        voters = validated_data.pop('voters', None)
        vacancies_table = validated_data.pop('vacancies_table', None)

        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()
            
            if voters is not None:
                instance.voting_members.all().delete()
                for user in voters:
                    VotingMember.objects.create(voting_session=instance, user=user)
            
            if vacancies_table is not None:
                for item in vacancies_table:
                    potok_id = item.get('potok_id')
                    if potok_id:
                        SessionVacancy.objects.update_or_create(
                            voting_session=instance,
                            potok_id=potok_id,
                            defaults={
                                'budget_places': item.get('budget_places', 0),
                                'paid_places': item.get('paid_places', 0)
                            }
                        )

        return instance


class VoteValidationMixin:
    def perform_vote_validation(self, attrs, user):
        session = attrs.get('session')
        application = attrs.get('application')
        
        if not session:
            raise serializers.ValidationError({'session': 'Необходимо указать сессию голосования'})
        if not application:
            raise serializers.ValidationError({'application': 'Необходимо указать заявление'})
        
        if application.voting_session != session:
            raise serializers.ValidationError(
                f'Заявление {application.reg_number} не включено в эту сессию'
            )
        
        if user and not session.voters.filter(id=user.id).exists():
            raise serializers.ValidationError(
                f'Пользователь {user.username} не включен в эту сессию в качестве голосующего'
            )
        
        vote_id = self.instance.id if self.instance else None
        if Vote.objects.filter(session=session, application=application, user=user).exclude(id=vote_id).exists():
            raise serializers.ValidationError('Вы уже оставили свой голос по этой заявке')
            
        return attrs


class VoteSerializer(VoteValidationMixin, serializers.ModelSerializer):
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
        user = self.context['request'].user if 'request' in self.context else data.get('user')
        return self.perform_vote_validation(data, user)


class VoteCreateSerializer(VoteValidationMixin, serializers.ModelSerializer):
    """Сериализатор для создания голоса (без user в теле запроса)."""

    class Meta:
        model = Vote
        fields = ['id', 'session', 'application', 'decision']
        read_only_fields = ['id']

    def validate(self, data):
        user = self.context['request'].user if 'request' in self.context else None
        return self.perform_vote_validation(data, user)