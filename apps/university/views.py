from rest_framework import viewsets

from .models import Faculty, Fgos, Potok, Profile, Specialty, EducationLevel, University
from .serializers import (
    FacultySerializer,
    FgosSerializer,
    PotokSerializer,
    ProfileSerializer,
    SpecialtySerializer,
    EducationLevelSerializer,
    UniversitySerializer,
)


class UniversityViewSet(viewsets.ModelViewSet):
    queryset = University.objects.all()
    serializer_class = UniversitySerializer


class EducationLevelViewSet(viewsets.ModelViewSet):
    queryset = EducationLevel.objects.all()
    serializer_class = EducationLevelSerializer


class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer


class SpecialtyViewSet(viewsets.ModelViewSet):
    queryset = Specialty.objects.all().select_related('faculty', 'education_level')
    serializer_class = SpecialtySerializer


class FgosViewSet(viewsets.ModelViewSet):
    queryset = Fgos.objects.all()
    serializer_class = FgosSerializer


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all().select_related('specialty', 'fgos', 'specialty__education_level')
    serializer_class = ProfileSerializer


class PotokViewSet(viewsets.ModelViewSet):
    queryset = Potok.objects.all().select_related('profile', 'profile__specialty')
    serializer_class = PotokSerializer