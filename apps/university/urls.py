from rest_framework.routers import DefaultRouter

from .views import (
    FacultyViewSet,
    FgosViewSet,
    PotokViewSet,
    ProfileViewSet,
    SpecialtyViewSet,
    EducationLevelViewSet,
    UniversityViewSet,
)

router = DefaultRouter()
router.register('universities', UniversityViewSet)
router.register('faculties', FacultyViewSet)
router.register('specialties', SpecialtyViewSet)
router.register('fgos', FgosViewSet)
router.register('profiles', ProfileViewSet)
router.register('potoki', PotokViewSet)
router.register('education-levels', EducationLevelViewSet)

urlpatterns = router.urls
