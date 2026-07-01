from django.db import transaction
from rest_framework import serializers

from apps.students.serializers import StudentListSerializer

from .models import Application, Benefit, BenefitType, Grades, Transfer


class BenefitTypeLookupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BenefitType
        fields = ['id', 'name']


class GradesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grades
        fields = ['count_5', 'count_4', 'count_3', 'count_pass']


class TransferSerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(source='university.name', read_only=True)
    specialty_code = serializers.CharField(source='specialty.specialty_code', read_only=True)
    specialty_name = serializers.CharField(source='specialty.name', read_only=True)

    class Meta:
        model = Transfer
        fields = [
            'university', 'university_name',
            'specialty', 'specialty_code', 'specialty_name',
            'profile',
            'study_form'
        ]


class BenefitSerializer(serializers.ModelSerializer):
    type_id = serializers.PrimaryKeyRelatedField(
        queryset=BenefitType.objects.all(), source='type', write_only=True
    )
    type = BenefitTypeLookupSerializer(read_only=True)

    class Meta:
        model = Benefit
        fields = ['id', 'type_id', 'type', 'text']


class ApplicationListSerializer(serializers.ModelSerializer):
    """Для компактной и быстрой таблицы всех заявок на фронтенде (с оптимизацией)"""
    student_fio = serializers.CharField(source='student.__str__', read_only=True)
    potok_name = serializers.CharField(source='potok.name', read_only=True)
    
    study_form_name = serializers.CharField(source='potok.study_form.name', read_only=True)
    education_level_name = serializers.CharField(source='potok.profile.education_level.name', read_only=True)
    
    # Человекочитаемые названия для TextChoices Django
    type_application_label = serializers.CharField(source='get_type_application_display', read_only=True)
    financial_form_label = serializers.CharField(source='get_financial_form_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    verdict_label = serializers.CharField(source='get_verdict_display', read_only=True)

    class Meta:
        model = Application
        fields = [
            'id',
            'reg_number',
            'student_fio',
            'potok_name',
            'study_form_name',
            'education_level_name',
            'type_application',
            'type_application_label',
            'financial_form',
            'financial_form_label',
            'academic_difference',
            'priority',
            'status',
            'status_label',
            'verdict',
            'verdict_label',
        ]


class ApplicationDetailSerializer(serializers.ModelSerializer):
    """Полная детальная карточка заявки для глубокого просмотра директорами"""
    student = StudentListSerializer(read_only=True)
    potok_name = serializers.CharField(source='potok.name', read_only=True)
    study_form_name = serializers.CharField(source='potok.study_form.name', read_only=True)
    education_level_name = serializers.CharField(source='potok.profile.education_level.name', read_only=True)
    
    grades = GradesSerializer(read_only=True)
    transfer_info = TransferSerializer(read_only=True)
    benefits = BenefitSerializer(many=True, read_only=True)
    
    type_application_label = serializers.CharField(source='get_type_application_display', read_only=True)
    financial_form_label = serializers.CharField(source='get_financial_form_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    verdict_label = serializers.CharField(source='get_verdict_display', read_only=True)

    class Meta:
        model = Application
        fields = '__all__'


class ApplicationCreateUpdateSerializer(serializers.ModelSerializer):
    """Мощный сериализатор-процессор для атомарной записи/изменения заявки оператором ПК"""
    grades = GradesSerializer()
    transfer_info = TransferSerializer()
    benefits = BenefitSerializer(many=True, required=False, default=[])

    class Meta:
        model = Application
        fields = [
            'id',
            'reg_number',
            'student',
            'type_application',
            'financial_form',
            'academic_difference',
            'priority',
            'minor_documents',
            'comm_student',
            'potok',
            'grades',
            'transfer_info',
            'benefits',
        ]

    @transaction.atomic
    def create(self, validated_data):
        grades_data = validated_data.pop('grades')
        transfer_data = validated_data.pop('transfer_info')
        benefits_data = validated_data.pop('benefits', [])

        application = Application.objects.create(**validated_data)

        Grades.objects.create(application=application, **grades_data)
        Transfer.objects.create(application=application, **transfer_data)

        for benefit_item in benefits_data:
            Benefit.objects.create(application=application, **benefit_item)

        return application

    @transaction.atomic
    def update(self, instance, validated_data):
        grades_data = validated_data.pop('grades', None)
        transfer_data = validated_data.pop('transfer_info', None)
        benefits_data = validated_data.pop('benefits', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if grades_data is not None:
            Grades.objects.update_or_create(application=instance, defaults=grades_data)

        if transfer_data is not None:
            Transfer.objects.update_or_create(application=instance, defaults=transfer_data)

        if benefits_data is not None:
            instance.benefits.all().delete()
            for benefit_item in benefits_data:
                Benefit.objects.create(application=instance, **benefit_item)

        return instance