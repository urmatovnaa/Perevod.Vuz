from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import (
    VotingSession,
    VotingMember,
    Vote,
    SessionVacancy,
)
from .serializers import (
    VotingSessionSerializer,
    VotingMemberSerializer,
    VoteSerializer,
    VoteCreateSerializer,
    SessionVacancySerializer,
)
from apps.users.permissions import IsRegistrationCompleted
from apps.applications.models import Application


class IsVoterOnly(BasePermission):
    """Доступ только для голосующих."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role == 'voter'


class IsAdminOrCommissionMember(BasePermission):
    """Доступ для админов и членов комиссии."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in ('admin', 'commission_member')


class IsAdminOnly(BasePermission):
    """Доступ только для админов."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role == 'admin'


class VotingSessionViewSet(viewsets.ModelViewSet):
    """CRUD для сессий голосования."""
    queryset = VotingSession.objects.all().prefetch_related(
        'status',
        'voters',
        'voting_members__user',
        'session_applications__student',
        'votes',
    )
    serializer_class = VotingSessionSerializer

    def get_permissions(self):
        if self.action == 'retrieve':
            permission_classes = [IsRegistrationCompleted, IsAuthenticated]
        elif self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsRegistrationCompleted, IsAdminOnly]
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
    
    @action(detail=True, methods=['post'], url_path='add-applications')
    def add_applications(self, request, pk=None):
        """
        Добавление заявлений в сессию.
        POST /api/v1/voting-sessions/{id}/add-applications/
        Body: {"application_ids": [1, 2, 3]}
        """
        session = self.get_object()
        application_ids = request.data.get('application_ids', [])
        
        if not application_ids:
            return Response(
                {'error': 'Не указаны ID заявлений'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Берем только заявления без сессии
        applications = Application.objects.filter(
            id__in=application_ids,
            voting_session__isnull=True
        )
        
        added = []
        skipped = []
        
        with transaction.atomic():
            for app in applications:
                app.voting_session = session
                app.save(update_fields=['voting_session'])
                added.append(app.id)
            
            # Проверяем, какие заявления пропущены (уже в другой сессии или не найдены)
            found_ids = set(applications.values_list('id', flat=True))
            skipped = set(application_ids) - found_ids
        
        return Response({
            'added': added,
            'skipped': list(skipped),
            'message': f'Добавлено {len(added)} заявлений. Пропущено {len(skipped)} (уже в сессии или не найдены)'
        })
    
    @action(detail=True, methods=['post'], url_path='remove-application')
    def remove_application(self, request, pk=None):
        """
        Удаление заявления из сессии.
        POST /api/v1/voting-sessions/{id}/remove-application/
        Body: {"application_id": 1}
        """
        session = self.get_object()
        application_id = request.data.get('application_id')
        
        if not application_id:
            return Response(
                {'error': 'Не указан ID заявления'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            app = Application.objects.get(id=application_id, voting_session=session)
        except Application.DoesNotExist:
            return Response(
                {'error': 'Заявление не найдено в этой сессии'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Проверяем, есть ли уже голоса по этому заявлению
        if Vote.objects.filter(session=session, application=app).exists():
            return Response(
                {'error': 'Нельзя удалить заявление, по которому уже есть голоса'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            app.voting_session = None
            app.save(update_fields=['voting_session'])
        
        return Response({'message': 'Заявление удалено из сессии'})
    
    @action(detail=True, methods=['get'], url_path='available-applications')
    def available_applications(self, request, pk=None):
        """
        Получить список заявлений, доступных для добавления в сессию.
        GET /api/v1/voting-sessions/{id}/available-applications/
        """
        # Заявления без сессии
        applications = Application.objects.filter(voting_session__isnull=True)
        
        from apps.applications.serializers import ApplicationListSerializer
        serializer = ApplicationListSerializer(applications, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'], url_path='results')
    def results(self, request, pk=None):
        """
        Получить результаты голосования по сессии.
        GET /api/v1/voting-sessions/{id}/results/
        """
        session = self.get_object()
        
        # Проверяем права
        user = request.user
        if user.role not in ('admin', 'commission_member') and not user.is_superuser:
            return Response(
                {'detail': 'У вас нет доступа к результатам голосования'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        results = []
        applications = session.session_applications.all().select_related('student', 'potok')
        
        for app in applications:
            accepted, votes_for, votes_against = session.calculate_result_for_application(app)
            results.append({
                'application_id': app.id,
                'reg_number': app.reg_number,
                'student': str(app.student),
                'potok': str(app.potok) if app.potok else None,
                'votes_for': votes_for,
                'votes_against': votes_against,
                'accepted': accepted,
            })
        
        return Response({
            'session_id': session.id,
            'date': session.date,
            'status': session.status,
            'total_voters': session.get_total_voters_count(),
            'results': results,
        })


class VotingMemberViewSet(viewsets.ModelViewSet):
    """CRUD для членов комиссии (связь сессия-пользователь)."""
    queryset = VotingMember.objects.all().select_related('voting_session', 'user')
    serializer_class = VotingMemberSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOnly]


class VoteViewSet(viewsets.ModelViewSet):
    """CRUD для голосов."""
    queryset = Vote.objects.all().select_related('session', 'application', 'user')
    
    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [IsRegistrationCompleted, IsVoterOnly]
        else:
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
            # Мажоритарный подсчет
            if votes_for > votes_against:
                application.verdict = Application.Verdict.ENROLL
            else:
                application.verdict = Application.Verdict.REJECT
            
            application.save(update_fields=['verdict'])

class SessionVacancyViewSet(viewsets.ModelViewSet):
    """CRUD для вакантных мест сессии."""
    queryset = SessionVacancy.objects.all().select_related('voting_session', 'potok__profile')
    serializer_class = SessionVacancySerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOnly]