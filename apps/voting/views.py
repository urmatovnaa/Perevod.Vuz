from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import (
    SessionStatus, 
    VotingSession, 
    Vote,
    SessionApplication,
    SessionVoter,
)
from .serializers import (
    SessionStatusSerializer,
    VotingSessionSerializer,
    VoteSerializer,
    VoteCreateSerializer,
)
from apps.users.permissions import IsRegistrationCompleted
from apps.applications.models import Application


class IsVoterOnly(BasePermission):
    """Доступ только для голосующих."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return False
        return request.user.role == 'voter'


class IsAdminOrCommissionMember(BasePermission):
    """Доступ для админов и членов комиссии."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in ('admin', 'commission_member')


class SessionStatusViewSet(viewsets.ModelViewSet):
    """CRUD для статусов сессий."""
    queryset = SessionStatus.objects.all()
    serializer_class = SessionStatusSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]


class VotingSessionViewSet(viewsets.ModelViewSet):
    """CRUD для сессий голосования."""
    queryset = VotingSession.objects.all().prefetch_related(
        'session_applications__application__student',
        'session_voters__user',
        'votes'
    )
    serializer_class = VotingSessionSerializer
    
    def get_permissions(self):
        if self.action == 'retrieve':
            # GET деталей - специальная проверка в самом методе
            permission_classes = [IsRegistrationCompleted, IsAuthenticated]
        else:
            permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]
        return [permission() for permission in permission_classes]
    
    def retrieve(self, request, *args, **kwargs):
        """
        GET /api/v1/voting-sessions/{id}/
        
        - Для админов и членов комиссии: полная информация
        - Для голосующих: 403 Forbidden
        """
        instance = self.get_object()
        user = request.user
        
        if user.role not in ('admin', 'commission_member') and not user.is_superuser:
            return Response(
                {'detail': 'У вас нет доступа к результатам голосования'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class VoteViewSet(viewsets.ModelViewSet):
    """CRUD для голосов."""
    queryset = Vote.objects.all().select_related('session', 'application', 'user')
    serializer_class = VoteSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            # Только голосующие могут создавать голоса
            permission_classes = [IsRegistrationCompleted, IsVoterOnly]
        else:
            # Просмотр голосов только для админов и членов комиссии
            permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return VoteCreateSerializer
        return VoteSerializer
    
    def perform_create(self, serializer):
        """
        Сохранение голоса с автоматическим подсчетом результатов.
        """
        user = self.request.user
        
        with transaction.atomic():
            # Сохраняем голос
            vote = serializer.save(user=user)

            
            # Обрабатываем результаты
            self._process_voting_results(vote)
    
    def _process_voting_results(self, vote):
        """
        Обработка результатов голосования.
        
        После каждого голоса проверяет, проголосовали ли все по заявлению.
        Если да - подсчитывает результаты и обновляет статус заявления.
        """
        session = vote.session
        application = vote.application
        
        # Получаем общее количество голосующих в сессии
        total_voters = session.voters.count()
        
        if total_voters == 0:
            return
        
        # Считаем сколько голосов уже собрано по этому заявлению
        collected_votes = Vote.objects.filter(
            session=session,
            application=application
        ).count()
        
        # Если проголосовали все назначенные голосующие
        if collected_votes == total_voters:
            # Считаем голоса ЗА и ПРОТИВ
            votes_for = Vote.objects.filter(
                session=session,
                application=application,
                decision=True
            ).count()
            votes_against = collected_votes - votes_for
            
            # Обновляем Application
            application.votes_for = votes_for
            application.votes_against = votes_against
            application.is_voting_completed = True
            
            # Мажоритарный подсчет
            if votes_for > votes_against:
                application.verdict = Application.Verdict.ENROLL
            else:
                application.verdict = Application.Verdict.REJECT
            
            application.save(update_fields=[
                'votes_for', 'votes_against', 'is_voting_completed', 'verdict'
            ])
