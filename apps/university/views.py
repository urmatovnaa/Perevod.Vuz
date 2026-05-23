from rest_framework import viewsets

from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyLanguage
from .serializers import (
    FacultySerializer,
    FgosSerializer,
    PotokSerializer,
    ProfileSerializer,
    SpecialtySerializer,
    StudyLanguageSerializer,
)


class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer


class SpecialtyViewSet(viewsets.ModelViewSet):
    queryset = Specialty.objects.all()
    serializer_class = SpecialtySerializer


class FgosViewSet(viewsets.ModelViewSet):
    queryset = Fgos.objects.all()
    serializer_class = FgosSerializer


class StudyLanguageViewSet(viewsets.ModelViewSet):
    queryset = StudyLanguage.objects.all()
    serializer_class = StudyLanguageSerializer


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer


class PotokViewSet(viewsets.ModelViewSet):
    queryset = Potok.objects.all()
    serializer_class = PotokSerializer
