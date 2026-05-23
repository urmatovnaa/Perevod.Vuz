from rest_framework.routers import DefaultRouter

from .views import (
    FacultyViewSet,
    FgosViewSet,
    PotokViewSet,
    ProfileViewSet,
    SpecialtyViewSet,
    StudyLanguageViewSet,
)

router = DefaultRouter()
router.register('faculties', FacultyViewSet)
router.register('specialties', SpecialtyViewSet)
router.register('fgos', FgosViewSet)
router.register('study-languages', StudyLanguageViewSet)
router.register('profiles', ProfileViewSet)
router.register('potoki', PotokViewSet)

urlpatterns = router.urls
