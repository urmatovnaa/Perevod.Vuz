from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated

from .models import (
    Citizenship,
    EventType,
    Student,
)
from .serializers import (
    CitizenshipLookupSerializer,
    EventTypeLookupSerializer,
    StudentCreateUpdateSerializer,
    StudentDetailSerializer,
    StudentListSerializer,
)


class StudentViewSet(viewsets.ModelViewSet):
    """
    Основной контур для работы со студентами кастомной админки.
    Предоставляет CRUD: список (GET), карточка (GET), создание (POST), обновление (PUT/PATCH), удаление (DELETE).
    """
    queryset = Student.objects.all().prefetch_related(
        'history__event_type',
        'student_citizenships__citizenship'
    ).order_by('last_name', 'first_name')
    
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        """Динамически переключаем сериализаторы под разные задачи фронтенда"""
        if self.action == 'retrieve':
            return StudentDetailSerializer
        
        if self.action in ['create', 'update', 'partial_update']:
            return StudentCreateUpdateSerializer
        
        return StudentListSerializer


class CitizenshipViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    Эндпоинт для справочника гражданств:
    - GET /api/v1/citizenships/ — отдает список стран для выпадающего списка (Select)
    - POST /api/v1/citizenships/ — позволяет оператору ПК создать новую страну прямо с фронта, если её нет в списке
    """
    queryset = Citizenship.objects.all().order_by('name')
    serializer_class = CitizenshipLookupSerializer
    permission_classes = [IsAuthenticated]


class EventTypeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Эндпоинт только для чтения справочника типов событий в истории:
    - GET /api/v1/event-types/ — наполняет выпадающий список (например: "Отчисление", "Восстановление")
    """
    queryset = EventType.objects.all().order_by('name')
    serializer_class = EventTypeLookupSerializer
    permission_classes = [IsAuthenticated]