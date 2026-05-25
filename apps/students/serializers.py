from rest_framework import serializers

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


class EventTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventType
        fields = '__all__'


class CitizenshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Citizenship
        fields = '__all__'


class StudentLanguageSerializer(serializers.ModelSerializer):
    language_display = serializers.SerializerMethodField()

    class Meta:
        model = StudentLanguage
        fields = '__all__'

    def get_language_display(self, obj: StudentLanguage) -> str:
        return obj.get_language_display()


class StudentHistorySerializer(serializers.ModelSerializer):
    event_type_name = serializers.CharField(source='event_type.name', read_only=True)

    class Meta:
        model = StudentHistory
        fields = '__all__'


class UniversitySerializer(serializers.ModelSerializer):
    class Meta:
        model = University
        fields = '__all__'


class TransferSerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(source='university.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)

    class Meta:
        model = Transfer
        fields = '__all__'


class StudentCitizenshipSerializer(serializers.ModelSerializer):
    citizenship_name = serializers.CharField(source='citizenship.name', read_only=True)

    class Meta:
        model = StudentCitizenship
        fields = '__all__'


class StudentSerializer(serializers.ModelSerializer):
    history = StudentHistorySerializer(many=True, read_only=True)
    languages = StudentLanguageSerializer(many=True, read_only=True)
    citizenships = StudentCitizenshipSerializer(
        source='student_citizenships',
        many=True,
        read_only=True,
    )
    transfers = TransferSerializer(many=True, read_only=True)

    class Meta:
        model = Student
        fields = '__all__'
