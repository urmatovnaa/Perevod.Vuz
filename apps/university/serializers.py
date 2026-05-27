from rest_framework import serializers

from .models import (
    Faculty, 
    Fgos, 
    Potok, 
    Profile, 
    Specialty, 
    StudyForm, 
    EducationLevel,
    SpecialtyEducationLevel,
    ProfileStudyForm,
)


class StudyFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudyForm
        fields = '__all__'


class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = '__all__'


class EducationLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationLevel
        fields = '__all__'


class SpecialtyEducationLevelSerializer(serializers.ModelSerializer):
    education_level_name = serializers.CharField(source='education_level.name', read_only=True)
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)

    class Meta:
        model = SpecialtyEducationLevel
        fields = '__all__'


class SpecialtySerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source='faculty.name', read_only=True)
    education_levels = serializers.SlugRelatedField(source='specialty_education_levels', slug_field='education_level__name')

    class Meta:
        model = Specialty
        fields = '__all__'

    def get_education_levels(self, obj: Specialty):
        levels = obj.specialty_education_levels.all()
        return SpecialtyEducationLevelSerializer(levels, many=True).data


class FgosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fgos
        fields = '__all__'


class ProfileStudyFormSerializer(serializers.ModelSerializer):
    study_form_name = serializers.CharField(source='study_form.name', read_only=True)
    profile_name = serializers.CharField(source='profile.name', read_only=True)

    class Meta:
        model = ProfileStudyForm
        fields = '__all__'


class ProfileSerializer(serializers.ModelSerializer):
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    fgos_name = serializers.CharField(source='fgos.name', read_only=True)
    study_forms = serializers.SlugRelatedField(source='profile_study_forms', slug_field='study_form__name')
    languages_display = serializers.SerializerMethodField()
    languages_list = serializers.ListField(source='languages', read_only=True)

    class Meta:
        model = Profile
        fields = '__all__'

    def get_study_forms(self, obj: Profile):
        forms = obj.profile_study_forms.all()
        return ProfileStudyFormSerializer(forms, many=True).data

    def get_languages_display(self, obj: Profile) -> str:
        return obj.get_languages_display()


class PotokSerializer(serializers.ModelSerializer):
    profile_name = serializers.CharField(source='profile.name', read_only=True)

    class Meta:
        model = Potok
        fields = '__all__'
