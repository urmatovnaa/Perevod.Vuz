from rest_framework.routers import DefaultRouter

from .views import (
    SessionStatusViewSet,
    VotingSessionViewSet,
    VotingMemberViewSet,
    VoteViewSet,
)

router = DefaultRouter()
router.register('session-statuses', SessionStatusViewSet, basename='session-status')
router.register('voting-sessions', VotingSessionViewSet, basename='voting-session')
router.register('voting-members', VotingMemberViewSet, basename='voting-member')
router.register('votes', VoteViewSet, basename='vote')

urlpatterns = router.urls