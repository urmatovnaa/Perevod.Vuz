from rest_framework.routers import DefaultRouter

from .views import (
    CitizenshipViewSet,
    EventTypeViewSet,
    StudentCitizenshipViewSet,
    StudentHistoryViewSet,
    StudentViewSet,
    TransferViewSet,
    UniversityViewSet,
    StudyFormViewSet,
    TransferStudyFormViewSet,
    StudentLanguageViewSet,
)

router = DefaultRouter()
router.register('students', StudentViewSet)
router.register('citizenships', CitizenshipViewSet)
router.register('student-citizenships', StudentCitizenshipViewSet)
router.register('student-languages', StudentLanguageViewSet)
router.register('event-types', EventTypeViewSet)
router.register('student-history', StudentHistoryViewSet)
router.register('universities', UniversityViewSet)
router.register('transfers', TransferViewSet)
router.register('transfer-study-forms', TransferStudyFormViewSet)
router.register('study-forms', StudyFormViewSet)

urlpatterns = router.urls
