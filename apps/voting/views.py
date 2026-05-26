from rest_framework import viewsets
from apps.voting.models import SessionStatus, VotingSession, VotingMember, Vote
from apps.voting.serializers import (
    SessionStatusSerializer,
    VotingSessionSerializer,
    VotingMemberSerializer,
    VoteSerializer,
)
from apps.users.serializers import UserSerializer


class SessionStatusViewSet(viewsets.ModelViewSet):
    """CRUD для статусов сессий."""
    queryset = SessionStatus.objects.all()
    serializer_class = SessionStatusSerializer


class VotingSessionViewSet(viewsets.ModelViewSet):
    """CRUD для сессий голосования."""
    queryset = VotingSession.objects.all()
    serializer_class = VotingSessionSerializer


class VotingMemberViewSet(viewsets.ModelViewSet):
    """CRUD для членов комиссии (связь сессия-пользователь)."""
    queryset = VotingMember.objects.all()
    serializer_class = VotingMemberSerializer


class VoteViewSet(viewsets.ModelViewSet):
    """CRUD для голосов."""
    queryset = Vote.objects.all()
    serializer_class = VoteSerializer
