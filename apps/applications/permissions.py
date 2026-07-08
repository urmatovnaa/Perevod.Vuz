from rest_framework.permissions import BasePermission

from apps.voting.models import VotingMember, VotingSession


class IsAdminOrCommissionMember(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return user.role in ('admin', 'commission_member')


class IsVoterOnly(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return user.role == 'voter'


class IsSessionParticipant(BasePermission):
    """Голосующий в сессии или член комиссии / админ."""

    message = 'Вы не участвуете в этой сессии голосования.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role in ('admin', 'commission_member'):
            return True
        if user.role != 'voter':
            return False
        
        session_id = view.kwargs.get('pk') or view.kwargs.get('session_pk')
        if not session_id:
            session_id = request.query_params.get('session') or request.data.get('session')
            
        if not session_id:
            return False
            
        return VotingMember.objects.filter(voting_session_id=session_id, user=user).exists()


def get_session_from_request(view, request):
    session_id = view.kwargs.get('pk') or view.kwargs.get('session_pk')
    if not session_id:
        session_id = request.query_params.get('session') or request.data.get('session')
    if not session_id:
        return None
    return VotingSession.objects.filter(pk=session_id).first()


def user_can_access_session(user, session):
    if not user or not user.is_authenticated or not session:
        return False
    if user.is_superuser or user.role in ('admin', 'commission_member'):
        return True
    if user.role == 'voter':
        return VotingMember.objects.filter(voting_session=session, user=user).exists()
    return False