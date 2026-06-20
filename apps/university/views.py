from rest_framework import viewsets
from rest_framework.permissions import SAFE_METHODS

from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyForm, EducationLevel
from .serializers import (
    FacultySerializer,
    FgosSerializer,
    PotokSerializer,
    ProfileSerializer,
    SpecialtySerializer,
    StudyFormSerializer,
    EducationLevelSerializer,
    SpecialtyEducationLevelSerializer,
    ProfileStudyFormSerializer,
    Language,
    ProfileLanguage,
)

from apps.users.permissions import IsRegistrationCompleted


class LanguageViewSet(viewsets.ModelViewSet):
    """CRUD для языков (аналог CitizenshipViewSet)"""
    queryset = Language.objects.all()
    serializer_class = LanguageSerializer


class ProfileLanguageViewSet(viewsets.ModelViewSet):
    """CRUD для языков профиля (аналог ProfileStudyFormViewSet)"""
    queryset = ProfileLanguage.objects.all()
    serializer_class = ProfileLanguageSerializer


class IsAdminOrCommissionMember(BasePermission):
    """Доступ для админов и членов комиссии."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in ('admin', 'commission_member')


class IsAdminOrCommissionMemberOrReadOnly(BasePermission):
    """GET доступ для всех, остальное - для админов и членов комиссии."""
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return IsAdminOrCommissionMember().has_permission(request, view)

    

class StudyFormViewSet(viewsets.ModelViewSet):
    queryset = StudyForm.objects.all()
    serializer_class = StudyFormSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class EducationLevelViewSet(viewsets.ModelViewSet):
    queryset = EducationLevel.objects.all()
    serializer_class = EducationLevelSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class SpecialtyViewSet(viewsets.ModelViewSet):
    queryset = Specialty.objects.all().select_related('faculty').prefetch_related(
        'specialty_education_levels__education_level')
    serializer_class = SpecialtySerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]

#
DirectionViewSet = SpecialtyViewSet

class SpecialtyEducationLevelViewSet(viewsets.ModelViewSet):
    queryset = SpecialtyEducationLevel.objects.all()
    serializer_class = SpecialtyEducationLevelSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class FgosViewSet(viewsets.ModelViewSet):
    queryset = Fgos.objects.all()
    serializer_class = FgosSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all().select_related('specialty', 'fgos').prefetch_related(
        'profile_study_forms__study_form')
    serializer_class = ProfileSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class ProfileStudyFormViewSet(viewsets.ModelViewSet):
    queryset = ProfileStudyForm.objects.all().select_related('specialty', 'fgos').prefetch_related(
        'profile_study_forms__study_form',
        'profile_languages__language',
    )
    serializer_class = ProfileStudyFormSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]


class PotokViewSet(viewsets.ModelViewSet):
    queryset = Potok.objects.all().select_related('profile')
    serializer_class = PotokSerializer
    permission_classes = [IsRegistrationCompleted, IsAdminOrCommissionMemberOrReadOnly]
