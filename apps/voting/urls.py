from rest_framework.routers import DefaultRouter
from apps.voting.views import (
    SessionStatusViewSet,
    VotingSessionViewSet,
    VoteViewSet,
)

router = DefaultRouter()
router.register('session-statuses', SessionStatusViewSet)
router.register('voting-sessions', VotingSessionViewSet)
router.register('votes', VoteViewSet)

urlpatterns = router.urls
