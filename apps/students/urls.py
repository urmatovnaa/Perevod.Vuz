from rest_framework.routers import DefaultRouter

from .views import (
    CitizenshipViewSet,
    EventTypeViewSet,
    StudentCitizenshipViewSet,
    StudentHistoryViewSet,
    StudentLanguageViewSet,
    StudentViewSet,
    TransferViewSet,
    UniversityViewSet,
)

router = DefaultRouter()
router.register('students', StudentViewSet)
router.register('student-languages', StudentLanguageViewSet)
router.register('citizenships', CitizenshipViewSet)
router.register('student-citizenships', StudentCitizenshipViewSet)
router.register('event-types', EventTypeViewSet)
router.register('student-history', StudentHistoryViewSet)
router.register('universities', UniversityViewSet)
router.register('transfers', TransferViewSet)

urlpatterns = router.urls
