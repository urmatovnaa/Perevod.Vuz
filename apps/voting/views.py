from rest_framework import viewsets, status, serializers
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
from apps.applications.serializers import (
    ApplicationListSerializer, 
    ProposedResultSerializer, 
    CommissionApplicationResultSerializer, 
    VotingApplicationListSerializer
)
from apps.applications.filters import ApplicationFilter
from apps.applications.services import (
    calculate_proposed_verdicts,
    build_proposed_result_data,
    build_commission_result_data,
    build_voting_application_data,
    get_session_applications_queryset
)


class IsCommissionMemberOrAdminOnly(BasePermission):
    """Право голоса имеют только члены комиссии, администраторы или суперпользователи."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in ('commission_member', 'admin')


class IsAdminOrCommissionMember(BasePermission):
    """Для чтения списков, просмотра результатов и интерфейса голосования."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in ('admin', 'commission_member')


class IsAdminOnly(BasePermission):
    """Для деструктивных действий, изменения настроек сессий, вакансий, участников."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role == 'admin'


class VotingSessionViewSet(viewsets.ModelViewSet):
    """CRUD сессий голосования и управление составом сессии."""
    queryset = VotingSession.objects.all().prefetch_related(
        'voters',
        'voting_members__user',
        'session_applications__student',
        'votes',
    )
    serializer_class = VotingSessionSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'complete', 'add_applications', 'remove_application']:
            permission_classes = [IsRegistrationCompleted, IsAdminOnly]
        elif self.action in ['list', 'retrieve', 'proposed_results', 'commission_results', 'voting_applications', 'available_applications']:
            permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]
        else:
            permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action == 'complete':
            return serializers.Serializer
        return super().get_serializer_class()

    def filter_queryset(self, queryset):
        if self.action == 'complete':
            return queryset
        return super().filter_queryset(queryset)

    @action(detail=True, methods=['post'], url_path='add-applications')
    def add_applications(self, request, pk=None):
        session = self.get_object()
        application_ids = request.data.get('application_ids', [])

        if not application_ids:
            return Response(
                {'error': 'Не указаны ID заявлений'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        applications = Application.objects.filter(
            id__in=application_ids,
            voting_session__isnull=True,
        )

        added = []
        with transaction.atomic():
            added = list(applications.values_list('id', flat=True))
            if added:
                applications.update(voting_session=session)

        found_ids = set(added)
        skipped = set(application_ids) - found_ids

        return Response({
            'added': added,
            'skipped': list(skipped),
            'message': (
                f'Добавлено {len(added)} заявлений. '
                f'Пропущено {len(skipped)} (уже в сессии или не найдены)'
            ),
        })

    @action(detail=True, methods=['post'], url_path='remove-application')
    def remove_application(self, request, pk=None):
        session = self.get_object()
        application_id = request.data.get('application_id')

        if not application_id:
            return Response(
                {'error': 'Не указан ID заявления'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        app = get_object_or_404(Application, id=application_id, voting_session=session)

        if Vote.objects.filter(session=session, application=app).exists():
            return Response(
                {'error': 'Нельзя удалить заявление, по которому уже есть голоса'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            app.voting_session = None
            app.save(update_fields=['voting_session'])

        return Response({'message': 'Заявление удалено из сессии'})

    @action(detail=True, methods=['get'], url_path='available-applications')
    def available_applications(self, request, pk=None):
        """Возвращает список заявок, еще не привязанных ни к одной сессии."""
        applications = Application.objects.filter(voting_session__isnull=True).select_related('student', 'potok')
        return Response(ApplicationListSerializer(applications, many=True).data)

    @action(detail=True, methods=['post'], url_path='complete')
    def complete(self, request, pk=None):
        """Завершить сессию после сбора всех голосов и рассчитать рекомендуемые вердикты."""
        session = self.get_object()

        if session.status == VotingSession.Status.COMPLETED:
            return Response({'detail': 'Сессия уже завершена'}, status=status.HTTP_400_BAD_REQUEST)

        can_complete, errors = session.can_be_completed()
        if not can_complete:
            return Response({'errors': errors}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            session.status = VotingSession.Status.COMPLETED
            session.save(update_fields=['status'])
            proposed = calculate_proposed_verdicts(session)

        return Response({
            'message': 'Сессия успешно завершена. Рекомендуемые вердикты сформированы.',
            'session_id': session.id,
            'status': session.status,
            'proposed_verdicts_count': len(proposed),
            'proposed_results_url': f'/api/v1/voting-sessions/{session.id}/proposed-results/',
        })

    @action(detail=True, methods=['get'], url_path='proposed-results')
    def proposed_results(self, request, pk=None):
        """Предложенные вердикты для конкретной сессии."""
        session = self.get_object()
        
        base_queryset = session.session_applications.select_related('student', 'potok')
        filterset = ApplicationFilter(request.GET, queryset=base_queryset, request=request)
        filtered_queryset = filterset.qs

        proposed = calculate_proposed_verdicts(session)
        data = [build_proposed_result_data(app, proposed) for app in filtered_queryset]

        return Response({
            'session_id': session.id,
            'status': session.status,
            'results': ProposedResultSerializer(data, many=True).data,
        })

    @action(detail=True, methods=['get'], url_path='commission-results')
    def commission_results(self, request, pk=None):
        """Данные для финального разбора и ручного выставления вердиктов комиссией."""
        session = self.get_object()
        
        base_queryset = session.session_applications.select_related('student', 'potok')
        filterset = ApplicationFilter(request.GET, queryset=base_queryset, request=request)
        filtered_queryset = filterset.qs

        proposed = calculate_proposed_verdicts(session)
        data = [build_commission_result_data(app, proposed) for app in filtered_queryset]

        return Response({
            'session_id': session.id,
            'status': session.status,
            'results': CommissionApplicationResultSerializer(data, many=True).data,
        })

    @action(detail=True, methods=['get'], url_path='applications')
    def voting_applications(self, request, pk=None):
        """Список заявок текущей сессии для интерфейса голосования конкретного пользователя."""
        session = self.get_object()
        
        applications = get_session_applications_queryset(session)
        filterset = ApplicationFilter(request.GET, queryset=applications, request=request)
        filtered_applications = filterset.qs

        data = [build_voting_application_data(session, app, request.user) for app in filtered_applications]
        
        return Response(VotingApplicationListSerializer(data, many=True).data)


class VotingMemberViewSet(viewsets.ModelViewSet):
    queryset = VotingMember.objects.all().select_related('voting_session', 'user')
    serializer_class = VotingMemberSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOnly]


class VoteViewSet(viewsets.ModelViewSet):
    """Управление голосами членов комиссии."""
    queryset = Vote.objects.all().select_related('session', 'application', 'user')

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [IsRegistrationCompleted, IsCommissionMemberOrAdminOnly]
        else:
            permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMember]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action == 'create':
            return VoteCreateSerializer
        return VoteSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SessionVacancyViewSet(viewsets.ModelViewSet):
    queryset = SessionVacancy.objects.all().select_related('voting_session', 'potok__profile')
    serializer_class = SessionVacancySerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOnly]