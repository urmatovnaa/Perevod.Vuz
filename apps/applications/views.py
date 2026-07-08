from django.db import models
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.users.permissions import IsRegistrationCompleted
from apps.voting.models import VotingSession

from .models import Application, ApplicationNote
from .filters import ApplicationFilter  
from .permissions import IsAdminOrCommissionMember, user_can_access_session
from .serializers import (
    ApplicationCreateUpdateSerializer,
    ApplicationDetailSerializer,
    ApplicationListSerializer,
    ApplicationNoteCreateSerializer,
    ApplicationNoteSerializer,
    ApplicationNoteUpdateSerializer,
    CommissionApplicationResultSerializer,
    CommissionVerdictUpdateSerializer,
    OwnApplicationNoteSerializer,
    ProposedResultSerializer,
    VotingApplicationDetailSerializer,
    VotingApplicationListSerializer,
)
from .services import (
    build_commission_result_data,
    build_proposed_result_data,
    build_voting_application_data,
    calculate_proposed_verdicts,
    get_session_applications_queryset,
)


def _get_voting_session_from_request(request, application=None):
    """
    ИСПРАВЛЕНО: Если передан объект заявки (application), 
    то сессия берется напрямую из него, без обязательного query-параметра.
    """
    session_id = request.query_params.get('voting_session')
    
    if not session_id and application and application.voting_session_id:
        session = application.voting_session
    elif session_id:
        session = VotingSession.objects.filter(pk=session_id).first()
    else:
        return None, Response(
            {'detail': 'Укажите query-параметр voting_session'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not session:
        return None, Response({'detail': 'Сессия не найдена'}, status=status.HTTP_404_NOT_FOUND)
    if not user_can_access_session(request.user, session):
        return None, Response({'detail': 'Нет доступа к сессии'}, status=status.HTTP_403_FORBIDDEN)
        
    return session, None


class ApplicationViewSet(viewsets.ModelViewSet):
    """
    Заявки на перевод.
    """
    permission_classes = [IsRegistrationCompleted, IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    filterset_fields = [
        'status',
        'type_application',
        'financial_form',
        'potok',
        'voting_session',
    ]
    search_fields = [
        'reg_number',
        'student__last_name',
        'student__first_name',
        'student__patronymic',
    ]
    ordering_fields = ['priority', 'academic_difference', 'reg_number']
    filterset_class = ApplicationFilter

    def get_queryset(self):
        queryset = Application.objects.all()

        if self.action in ('list', 'for_voting', 'proposed_results', 'commission_results'):
            return queryset.select_related(
                'student', 
                'potok__profile__specialty'
            ).prefetch_related(
                'grades', 
                'benefits'
            )

        if self.action == 'retrieve':
            return queryset.select_related(
                'student', 
                'transfer_info__university',
                'transfer_info__specialty', 
                'potok__profile__specialty', 
                'voting_session'
            ).prefetch_related( 
                'grades',
                'benefits__type'
            )

        return queryset

    def get_serializer_class(self):
        if self.action == 'retrieve' and self.request.query_params.get('scope') == 'voting':
            return VotingApplicationDetailSerializer
        if self.action == 'list' and self.request.query_params.get('scope') == 'voting':
            return VotingApplicationListSerializer
            
        if self.action == 'list':
            return ApplicationListSerializer
        if self.action == 'retrieve':
            return ApplicationDetailSerializer
        if self.action == 'commission_verdict':
            return CommissionVerdictUpdateSerializer
        return ApplicationCreateUpdateSerializer

    def list(self, request, *args, **kwargs):
        if request.query_params.get('scope') == 'voting':
            return self.for_voting(request)
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        if request.query_params.get('scope') == 'voting':
            application = get_object_or_404(self.get_queryset(), pk=kwargs['pk'])
            session, error_response = _get_voting_session_from_request(request, application=application)
            if error_response:
                return error_response

            data = build_voting_application_data(session, application, request.user)
            return Response(VotingApplicationDetailSerializer(data).data)

        return super().retrieve(request, *args, **kwargs)

    
    @action(
        detail=True,
        methods=['patch'],
        url_path='commission-verdict',
        permission_classes=[IsRegistrationCompleted, IsAuthenticated, IsAdminOrCommissionMember],
    )
    def commission_verdict(self, request, pk=None):
        application = get_object_or_404(Application, pk=pk)
        session, error_response = _get_voting_session_from_request(request, application=application)
        if error_response:
            return error_response

        if session.status != VotingSession.Status.COMPLETED:
            return Response(
                {'detail': 'Вердикт можно выставить только после завершения сессии'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        application.verdict = serializer.validated_data['verdict']
        application.comm_verdict = serializer.validated_data.get('comm_verdict', '')
        application.save(update_fields=['verdict', 'comm_verdict'])

        proposed = calculate_proposed_verdicts(session)
        result = build_commission_result_data(application, proposed)
        
        return Response(CommissionApplicationResultSerializer(result).data)


class ApplicationNoteViewSet(viewsets.ModelViewSet):
    permission_classes = [IsRegistrationCompleted, IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_serializer_class(self):
        if self.action == 'create':
            return ApplicationNoteCreateSerializer
        if self.action in ['update', 'partial_update']:
            return ApplicationNoteUpdateSerializer
        return ApplicationNoteSerializer

    def get_queryset(self):
        # Фильтруем по заявке из URL сразу для всех экшенов
        application_id = self.kwargs.get('application_pk')
        user = self.request.user
        
        qs = ApplicationNote.objects.filter(application_id=application_id).select_related('application', 'session', 'author')
        
        if user.is_superuser or user.role == 'admin':
            return qs
        if user.role == 'commission_member':
            return qs.filter(session__voting_members__user=user)
        if user.role == 'voter':
            return qs.filter(session__voters=user)

        return ApplicationNote.objects.none()

    def list(self, request, *args, **kwargs):
        if getattr(self, 'swagger_fake_view', False):
            return Response([])

        application_id = self.kwargs.get('application_pk')
        
        from apps.applications.models import Application
        from .permissions import user_can_access_session
        
        application = get_object_or_404(Application, pk=application_id)
        session = application.voting_session
        
        if not session:
            return Response({'detail': 'Заявка не связана ни с одной сессией голосования'}, status=status.HTTP_404_NOT_FOUND)
            
        if not user_can_access_session(request.user, session):
            return Response({'detail': 'Нет доступа к сессии этой заявки'}, status=status.HTTP_403_FORBIDDEN)

        user = request.user
        all_notes = list(self.get_queryset())

        other_voter_notes = []
        my_voter_note = None
        my_commission_note = None

        for note in all_notes:
            if note.author_role == ApplicationNote.Role.VOTER:
                if note.author_id == user.id:
                    my_voter_note = note
                else:
                    other_voter_notes.append(note)
            elif note.author_role in (ApplicationNote.Role.COMMISSION_MEMBER, ApplicationNote.Role.ADMIN):
                if note.author_id == user.id:
                    my_commission_note = note

        data = {
            'voter_notes': ApplicationNoteSerializer(other_voter_notes, many=True).data,
            'my_note': OwnApplicationNoteSerializer(my_voter_note).data if my_voter_note else None,
        }

        if user.is_superuser or user.role in ('admin', 'commission_member'):
            data['my_commission_note'] = (
                OwnApplicationNoteSerializer(my_commission_note).data 
                if my_commission_note else None
            )

        return Response(data)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def update(self, request, *args, **kwargs):
        note = self.get_object()
        
        from apps.voting.models import VotingSession
        if note.session.status == VotingSession.Status.COMPLETED:
            return Response({'detail': 'Нельзя редактировать примечания в завершенной сессии'}, status=status.HTTP_400_BAD_REQUEST)
            
        if note.author_id != request.user.id:
            return Response({'detail': 'Можно редактировать только своё примечание'}, status=status.HTTP_403_FORBIDDEN)
            
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        note = self.get_object()
        
        from apps.voting.models import VotingSession
        if note.session.status == VotingSession.Status.COMPLETED:
            return Response({'detail': 'Нельзя удалять примечания в завершенной сессии'}, status=status.HTTP_400_BAD_REQUEST)
            
        if note.author_id != request.user.id:
            return Response({'detail': 'Можно удалять только своё примечание'}, status=status.HTTP_403_FORBIDDEN)
            
        return super().destroy(request, *args, **kwargs)