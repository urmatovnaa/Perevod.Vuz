from rest_framework import serializers
from models import SessionStatus, VotingSession, VotingMember, Vote
from apps.users.models import User


class SessionStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = SessionStatus
        fields = '__all__'


class VotingSessionSerializer(serializers.ModelSerializer):
    status_name = serializers.CharField(source='status.name', read_only=True)
    
    class Meta:
        model = VotingSession
        fields = '__all__'


class VotingMemberSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    voting_session_date = serializers.DateField(source='voting_session.date', read_only=True)
    
    class Meta:
        model = VotingMember
        fields = '__all__'


class VoteSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField((source='user.username', read_only=True)
    decision_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Vote
        fields = '__all__'
        read_only_fields = ('id',)
    
    def get_decision_display(self, obj):
        return 'За' if obj.decision else 'Против'
