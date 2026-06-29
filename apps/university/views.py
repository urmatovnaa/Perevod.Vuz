from rest_framework import viewsets

from .models import Faculty, Fgos, Potok, Profile, Specialty, EducationLevel, SpecialtyEducationLevel
from .serializers import (
    FacultySerializer,
    FgosSerializer,
    PotokSerializer,
    ProfileSerializer,
    SpecialtySerializer,
    EducationLevelSerializer,
    SpecialtyEducationLevelSerializer,
)


class EducationLevelViewSet(viewsets.ModelViewSet):
    queryset = EducationLevel.objects.all()
    serializer_class = EducationLevelSerializer


class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer


class SpecialtyViewSet(viewsets.ModelViewSet):
    queryset = Specialty.objects.all().select_related('faculty').prefetch_related(
        'specialty_education_levels__education_level')
    serializer_class = SpecialtySerializer


class SpecialtyEducationLevelViewSet(viewsets.ModelViewSet):
    queryset = SpecialtyEducationLevel.objects.all()
    serializer_class = SpecialtyEducationLevelSerializer


class FgosViewSet(viewsets.ModelViewSet):
    queryset = Fgos.objects.all()
    serializer_class = FgosSerializer


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all().select_related('specialty', 'fgos')
    serializer_class = ProfileSerializer


class PotokViewSet(viewsets.ModelViewSet):
    queryset = Potok.objects.all().select_related('profile')
    serializer_class = PotokSerializer
