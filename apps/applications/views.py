from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Application
from .serializers import (
    ApplicationCreateUpdateSerializer,
    ApplicationDetailSerializer,
    ApplicationListSerializer,
)


class ApplicationViewSet(viewsets.ModelViewSet):
    """
    ViewSet для обработки всех операций с заявками на перевод.
    Включает автоматическую фильтрацию, поиск и динамическую смену сериализаторов.
    """
    permission_classes = [IsAuthenticated]
    
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    filterset_fields = [
        'status', 
        'type_application', 
        'financial_form', 
        'potok', 
        'potok__study_form',
        'potok__profile__education_level'
    ]
    
    search_fields = [
        'reg_number', 
        'student__last_name', 
        'student__first_name', 
        'student__patronymic'
    ]
    
    ordering_fields = ['priority', 'academic_difference', 'reg_number', 'created_at']

    def get_queryset(self):
        """
        Оптимизируем запросы к базе данных. 
        Жадная загрузка (Eager Loading) исключает сотни мелких запросов при выводе списков.
        """
        queryset = Application.objects.all()
        
        if self.action == 'list':
            return queryset.select_related(
                'student', 
                'potok__study_form', 
                'potok__profile__education_level'
            )
        
        if self.action == 'retrieve':
            return queryset.select_related(
                'student',
                'grades',
                'transfer_info__university',
                'transfer_info__specialty',
                'transfer_info__study_form',
                'potok__study_form',
                'potok__profile__education_level',
                'voting_session__status'
            ).prefetch_related(
                'benefits__type'
            )
            
        return queryset

    def get_serializer_class(self):
        """
        Динамически выбираем сериализатор в зависимости от действия (action).
        """
        if self.action == 'list':
            return ApplicationListSerializer
        if self.action == 'retrieve':
            return ApplicationDetailSerializer
        
        return ApplicationCreateUpdateSerializer