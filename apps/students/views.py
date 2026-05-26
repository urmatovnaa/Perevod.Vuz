from rest_framework import viewsets
from apps.university.models import StudyForm
from apps.university.serializers import StudyFormSerializer

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    Transfer,
    University,
    TransferStudyForm,
)
from .serializers import (
    CitizenshipSerializer,
    EventTypeSerializer,
    StudentCitizenshipSerializer,
    StudentHistorySerializer,
    StudentSerializer,
    TransferSerializer,
    UniversitySerializer,
    TransferStudyFormSerializer,
)


class StudyFormViewSet(viewsets.ModelViewSet):
    queryset = StudyForm.objects.all()
    serializer_class = StudyFormSerializer
    

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer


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
    

class TransferStudyFormViewSet(viewsets.ModelViewSet):
    queryset = TransferStudyForm.objects.all()
    serializer_class = TransferStudyFormSerializer
