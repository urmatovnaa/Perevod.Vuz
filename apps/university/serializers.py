from rest_framework import serializers

from .models import Faculty, Fgos, Potok, Profile, Specialty, StudyLanguage


class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = '__all__'


class SpecialtySerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source='faculty.name', read_only=True)

    class Meta:
        model = Specialty
        fields = '__all__'


class FgosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fgos
        fields = '__all__'


class StudyLanguageSerializer(serializers.ModelSerializer):
    language_display = serializers.SerializerMethodField()

    class Meta:
        model = StudyLanguage
        fields = '__all__'

    def get_language_display(self, obj: StudyLanguage) -> str:
        return obj.get_language_display()


class ProfileSerializer(serializers.ModelSerializer):
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    fgos_name = serializers.CharField(source='fgos.name', read_only=True)
    study_languages = StudyLanguageSerializer(many=True, read_only=True)

    class Meta:
        model = Profile
        fields = '__all__'


class PotokSerializer(serializers.ModelSerializer):
    profile_name = serializers.CharField(source='profile.name', read_only=True)

    class Meta:
        model = Potok
        fields = '__all__'
