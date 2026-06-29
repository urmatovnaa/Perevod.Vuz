from rest_framework import serializers

from .models import (
    Faculty, 
    Fgos, 
    Potok, 
    Profile, 
    Specialty, 
    EducationLevel,
    University,
)


class UniversitySerializer(serializers.ModelSerializer):
    class Meta:
        model = University
        fields = '__all__'


class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = '__all__'


class EducationLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationLevel
        fields = '__all__'


class SpecialtySerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source='faculty.name', read_only=True)
    education_level_name = serializers.CharField(source='education_level.name', read_only=True)

    class Meta:
        model = Specialty
        fields = '__all__'


class FgosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fgos
        fields = '__all__'


class ProfileSerializer(serializers.ModelSerializer):
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    fgos_name = serializers.CharField(source='fgos.name', read_only=True)
    language_display = serializers.CharField(source='get_language_display', read_only=True)

    class Meta:
        model = Profile
        fields = '__all__'

    def get_languages_display(self, obj: Profile) -> str:
        return obj.get_languages_display()
    


class PotokSerializer(serializers.ModelSerializer):
    profile_name = serializers.CharField(source='profile.name', read_only=True)
    study_form_display = serializers.CharField(source='get_study_form_display', read_only=True)


    class Meta:
        model = Potok
        fields = '__all__'

    def get_study_forms_display(self, obj: Profile) -> str:
        return obj.get_study_forms_display()
