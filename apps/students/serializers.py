from rest_framework import serializers
from django.db import transaction
from .models import Student, Citizenship, StudentCitizenship, EventType, StudentHistory


class CitizenshipLookupSerializer(serializers.ModelSerializer):
    """Простой сериализатор для вывода списка стран в выпадающих списках (Select)"""
    class Meta:
        model = Citizenship
        fields = ['id', 'name']


class EventTypeLookupSerializer(serializers.ModelSerializer):
    """Простой сериализатор для вывода типов событий в выпадающих списках (Select)"""
    class Meta:
        model = EventType
        fields = ['id', 'name']


class StudentHistoryReadSerializer(serializers.ModelSerializer):
    """Для отображения истории внутри полной карточки студента (с текстом типа события)"""
    event_type_name = serializers.CharField(source='event_type.name', read_only=True)
    status_reason_display = serializers.CharField(source='get_status_reason_display', read_only=True)

    class Meta:
        model = StudentHistory
        fields = ['id', 'event_type_name', 'date', 'document', 'reason', 'status_reason', 'status_reason_display']


class StudentCitizenshipReadSerializer(serializers.ModelSerializer):
    """Для отображения гражданств внутри полной карточки студента"""
    citizenship_name = serializers.CharField(source='citizenship.name', read_only=True)

    class Meta:
        model = StudentCitizenship
        fields = ['id', 'citizenship_id', 'citizenship_name']


class StudentHistoryCreateSerializer(serializers.ModelSerializer):
    """Для добавления записей истории при создании/редактировании студента"""
    class Meta:
        model = StudentHistory
        fields = ['event_type', 'date', 'document', 'reason', 'status_reason']


class StudentListSerializer(serializers.ModelSerializer):
    """'Легкий' сериализатор для общего списка студентов (для таблицы на фронте)"""
    class Meta:
        model = Student
        fields = ['id', 'last_name', 'first_name', 'patronymic', 'snils']


class StudentDetailSerializer(serializers.ModelSerializer):
    """Полная детальная карточка студента (только для чтения / GET-запросов)"""
    history = StudentHistoryReadSerializer(many=True, read_only=True)
    student_citizenships = StudentCitizenshipReadSerializer(many=True, read_only=True)
    languages_display = serializers.ListField(child=serializers.CharField(), source='languages')

    class Meta:
        model = Student
        fields = [
            'id', 'last_name', 'first_name', 'patronymic', 
            'snils', 'languages_display', 'student_citizenships', 'history'
        ]


class StudentCreateUpdateSerializer(serializers.ModelSerializer):
    """Мощный сериализатор для создания и изменения студента через кастомную админку фронтенда"""
    
    citizenship_ids = serializers.PrimaryKeyRelatedField(
        queryset=Citizenship.objects.all(),
        many=True,
        write_only=True,
        source='citizenships'
    )
    
    history_records = StudentHistoryCreateSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = Student
        fields = ['last_name', 'first_name', 'patronymic', 'snils', 'languages', 'citizenship_ids', 'history_records']

    def create(self, validated_data):
        history_data = validated_data.pop('history_records', [])
        
        with transaction.atomic():
            student = super().create(validated_data)
            
            for history_item in history_data:
                StudentHistory.objects.create(student=student, **history_item)
                
            return student

    def update(self, instance, validated_data):
        history_data = validated_data.pop('history_records', None)
        
        with transaction.atomic():
            student = super().update(instance, validated_data)
            
            if history_data is not None:
                for history_item in history_data:
                    StudentHistory.objects.create(student=student, **history_item)
                    
            return student