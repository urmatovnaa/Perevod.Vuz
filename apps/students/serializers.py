from rest_framework import serializers
from apps.university.models import StudyForm

from .models import (
    Citizenship,
    EventType,
    Student,
    StudentCitizenship,
    StudentHistory,
    Transfer,
    University,
    TransferStudyForm,
    StudentLanguage,
)
from apps.university.models import Language


class LanguageSerializer(serializers.ModelSerializer):
    """Сериализатор для языков"""
    class Meta:
        model = Language
        fields = '__all__'


class StudentLanguageSerializer(serializers.ModelSerializer):
    """Сериализатор для связи студент-язык (аналог StudentCitizenshipSerializer)"""
    language_name = serializers.CharField(source='language.name', read_only=True)
    
    class Meta:
        model = StudentLanguage
        fields = '__all__'


class StudyFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudyForm
        fields = '__all__'


class EventTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventType
        fields = '__all__'


class CitizenshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Citizenship
        fields = '__all__'


class StudentHistorySerializer(serializers.ModelSerializer):
    event_type_name = serializers.CharField(source='event_type.name', read_only=True)

    class Meta:
        model = StudentHistory
        fields = '__all__'


class UniversitySerializer(serializers.ModelSerializer):
    class Meta:
        model = University
        fields = '__all__'


class TransferStudyFormSerializer(serializers.ModelSerializer):
    study_form_name = serializers.CharField(source='study_form.name', read_only=True)
    transfer_info = serializers.CharField(source='transfer.__str__', read_only=True)

    class Meta:
        model = TransferStudyForm
        fields = '__all__'


class TransferSerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(source='university.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)
    study_forms = serializers.SlugRelatedField(
        source='transfer_study_forms',
        many=True,
        read_only=True,
        slug_field='study_form__name')
    
    class Meta:
        model = Transfer
        fields = '__all__'

    def get_study_forms(self, obj: Transfer):
        forms = obj.transfer_study_forms.all()
        return TransferStudyFormSerializer(forms, many=True).data


class StudentCitizenshipSerializer(serializers.ModelSerializer):
    citizenship_name = serializers.CharField(source='citizenship.name', read_only=True)

    class Meta:
        model = StudentCitizenship
        fields = '__all__'


class StudentSerializer(serializers.ModelSerializer):
    history = StudentHistorySerializer(many=True, read_only=True)
    citizenships = serializers.SlugRelatedField(
        source='student_citizenships',
        many=True,
        read_only=True,
        slug_field='citizenship__name'
    )
    transfers = TransferSerializer(many=True, read_only=True)
    languages = serializers.SlugRelatedField(
        source='student_languages',
        many=True,
        read_only=True,
        slug_field='language__name'
    )

    class Meta:
        model = Student
        fields = '__all__'
