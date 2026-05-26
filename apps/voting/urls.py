from rest_framework.routers import DefaultRouter
from apps.voting.views import (
    SessionStatusViewSet,
    VotingSessionViewSet,
    VotingMemberViewSet,
    VoteViewSet,
)

router = DefaultRouter()
router.register('session-statuses', SessionStatusViewSet)
router.register('voting-sessions', VotingSessionViewSet)
router.register('voting-members', VotingMemberViewSet)
router.register('votes', VoteViewSet)

urlpatterns = router.urls
