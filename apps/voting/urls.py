from rest_framework.routers import DefaultRouter

from .views import (
    VotingSessionViewSet,
    VotingMemberViewSet,
    VoteViewSet,
    SessionVacancyViewSet,
)

router = DefaultRouter()
router.register('voting-sessions', VotingSessionViewSet, basename='voting-session')
router.register('voting-members', VotingMemberViewSet, basename='voting-member')
router.register('votes', VoteViewSet, basename='vote')
router.register('session-vacancies', SessionVacancyViewSet, basename='session-vacancy')

urlpatterns = router.urls