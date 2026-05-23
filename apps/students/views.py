from rest_framework import viewsets

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    StudentLanguage,
    Transfer,
    University,
)
from .serializers import (
    CitizenshipSerializer,
    EventTypeSerializer,
    StudentCitizenshipSerializer,
    StudentHistorySerializer,
    StudentLanguageSerializer,
    StudentSerializer,
    TransferSerializer,
    UniversitySerializer,
)


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer


class StudentLanguageViewSet(viewsets.ModelViewSet):
    queryset = StudentLanguage.objects.all()
    serializer_class = StudentLanguageSerializer


class CitizenshipViewSet(viewsets.ModelViewSet):
    queryset = Citizenship.objects.all()
    serializer_class = CitizenshipSerializer


class StudentCitizenshipViewSet(viewsets.ModelViewSet):
    queryset = StudentCitizenship.objects.all()
    serializer_class = StudentCitizenshipSerializer


class EventTypeViewSet(viewsets.ModelViewSet):
    queryset = EventType.objects.all()
    serializer_class = EventTypeSerializer


class StudentHistoryViewSet(viewsets.ModelViewSet):
    queryset = StudentHistory.objects.all()
    serializer_class = StudentHistorySerializer


class UniversityViewSet(viewsets.ModelViewSet):
    queryset = University.objects.all()
    serializer_class = UniversitySerializer


class TransferViewSet(viewsets.ModelViewSet):
    queryset = Transfer.objects.all()
    serializer_class = TransferSerializer
