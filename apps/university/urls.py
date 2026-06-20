from rest_framework.routers import DefaultRouter

from .views import (
    FacultyViewSet,
    DirectionViewSet,
    FgosViewSet,
    PotokViewSet,
    ProfileViewSet,
    SpecialtyViewSet,
    StudyFormViewSet,
    EducationLevelViewSet,
    SpecialtyEducationLevelViewSet,
    ProfileStudyFormViewSet,
    LanguageViewSet,
    ProfileLanguageViewSet,
)

router = DefaultRouter()
router.register('faculties', FacultyViewSet)
router.register('directions', DirectionViewSet)
router.register('specialties', SpecialtyViewSet)
router.register('specialty-education-levels', SpecialtyEducationLevelViewSet)
router.register('fgos', FgosViewSet)
router.register('profiles', ProfileViewSet)
router.register('profile-study-forms', ProfileStudyFormViewSet)
router.register('profile-languages', ProfileLanguageViewSet)
router.register('potoki', PotokViewSet)
router.register('study-forms', StudyFormViewSet)
router.register('education-levels', EducationLevelViewSet)
router.register('languages', LanguageViewSet) 

urlpatterns = router.urls
