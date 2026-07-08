from django.db import transaction
from rest_framework import serializers

from django.shortcuts import get_object_or_404

from apps.students.serializers import StudentListSerializer
from .models import Application, ApplicationNote, Benefit, BenefitType, Grades, Transfer


class BenefitTypeLookupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BenefitType
        fields = ['id', 'name']


class GradesSerializer(serializers.ModelSerializer):
    average_grade = serializers.FloatField(read_only=True)

    class Meta:
        model = Grades
        fields = ['count_5', 'count_4', 'count_3', 'count_pass', 'average_grade']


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
            'study_form',
        ]


class BenefitSerializer(serializers.ModelSerializer):
    type_id = serializers.PrimaryKeyRelatedField(
        queryset=BenefitType.objects.all(), source='type', write_only=True
    )
    type = BenefitTypeLookupSerializer(read_only=True)

    class Meta:
        model = Benefit
        fields = ['id', 'type_id', 'type', 'text']


class ApplicationNoteSerializer(serializers.ModelSerializer):
    author_fio = serializers.CharField(source='author.get_full_name', read_only=True)

    class Meta:
        model = ApplicationNote
        fields = ['id', 'author', 'author_fio', 'author_role', 'text', 'created_at', 'updated_at']


class OwnApplicationNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationNote
        fields = ['id', 'text', 'author_role', 'created_at', 'updated_at']
        read_only_fields = ['id', 'author_role', 'created_at', 'updated_at']


class ApplicationNoteUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationNote
        fields = ['text']


class ApplicationNoteCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationNote
        fields = ['id', 'text']  
        read_only_fields = ['id']

    def validate(self, data):
        request = self.context['request']
        user = request.user
        
        view = self.context['view']
        application_id = view.kwargs.get('application_pk')

        from apps.applications.models import Application
        from apps.voting.models import VotingSession

        application = get_object_or_404(Application, pk=application_id)
        session = application.voting_session
        
        if not session:
            raise serializers.ValidationError(
                'К этой заявке нельзя оставить примечание, так как она не участвует в сессии голосования.'
            )

        if session.status == VotingSession.Status.COMPLETED:
            raise serializers.ValidationError(
                'Голосование по этой сессии уже завершено. Добавление примечаний заблокировано.'
            )

        if user.is_superuser or user.role == 'admin':
            author_role = ApplicationNote.Role.ADMIN
        elif user.role == 'commission_member':
            author_role = ApplicationNote.Role.COMMISSION_MEMBER
        elif user.role == 'voter':
            if not session.voters.filter(id=user.id).exists():
                raise serializers.ValidationError('Вы не назначены голосующим в сессии этой заявки.')
            author_role = ApplicationNote.Role.VOTER
        else:
            raise serializers.ValidationError('Недостаточно прав для создания примечания.')

        data['application'] = application
        data['session'] = session
        data['author_role'] = author_role
        return data

    def create(self, validated_data):
        user = self.context['request'].user
        
        note, _created = ApplicationNote.objects.update_or_create(
            session=validated_data['session'],
            application=validated_data['application'],
            author=user,
            defaults={
                'author_role': validated_data['author_role'],
                'text': validated_data['text'],
            },
        )
        return note


class ApplicationListSerializer(serializers.ModelSerializer):
    student_fio = serializers.CharField(source='student.__str__', read_only=True)
    potok_name = serializers.CharField(source='potok.name', read_only=True)
    study_form_name = serializers.CharField(source='potok.get_study_form_display', read_only=True)
    education_level_name = serializers.CharField(
        source='potok.profile.specialty.education_level.name', read_only=True
    )
    type_application_label = serializers.CharField(
        source='get_type_application_display', read_only=True
    )
    financial_form_label = serializers.CharField(
        source='get_financial_form_display', read_only=True
    )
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
            'voting_session',
        ]


class ApplicationDetailSerializer(serializers.ModelSerializer):
    student = StudentListSerializer(read_only=True)
    potok_name = serializers.CharField(source='potok.name', read_only=True)
    study_form_name = serializers.CharField(source='potok.get_study_form_display', read_only=True)
    education_level_name = serializers.CharField(
        source='potok.profile.specialty.education_level.name', read_only=True
    )
    grades = GradesSerializer(read_only=True)
    transfer_info = TransferSerializer(read_only=True)
    benefits = BenefitSerializer(many=True, read_only=True)
    type_application_label = serializers.CharField(
        source='get_type_application_display', read_only=True
    )
    financial_form_label = serializers.CharField(
        source='get_financial_form_display', read_only=True
    )
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    verdict_label = serializers.CharField(source='get_verdict_display', read_only=True)

    class Meta:
        model = Application
        fields = '__all__'


class ApplicationCreateUpdateSerializer(serializers.ModelSerializer):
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
            grades_instance = getattr(instance, 'grades', None)
            if grades_instance:
                for attr, value in grades_data.items():
                    setattr(grades_instance, attr, value)
                grades_instance.save()
            else:
                Grades.objects.create(application=instance, **grades_data)

        if transfer_data is not None:
            transfer_instance = getattr(instance, 'transfer_info', None)
            if transfer_instance:
                for attr, value in transfer_data.items():
                    setattr(transfer_instance, attr, value)
                transfer_instance.save()
            else:
                Transfer.objects.create(application=instance, **transfer_data)

        if benefits_data is not None:
            instance.benefits.all().delete()
            for benefit_item in benefits_data:
                Benefit.objects.create(application=instance, **benefit_item)

        return instance


class VotingApplicationListSerializer(serializers.Serializer):
    id = serializers.IntegerField(source='application.id')
    reg_number = serializers.CharField(source='application.reg_number')
    student_fio = serializers.SerializerMethodField()
    potok_name = serializers.CharField(source='application.potok.name', default='')
    type_application = serializers.CharField(source='application.type_application')
    type_application_label = serializers.CharField(
        source='application.get_type_application_display',
    )
    financial_form = serializers.CharField(source='application.financial_form')
    financial_form_label = serializers.CharField(
        source='application.get_financial_form_display',
    )
    academic_difference = serializers.IntegerField(source='application.academic_difference')
    average_grade = serializers.SerializerMethodField()
    benefits_count = serializers.IntegerField()
    votes_for = serializers.IntegerField()
    votes_against = serializers.IntegerField()
    my_vote = serializers.BooleanField(allow_null=True)
    my_note = serializers.CharField(allow_null=True)
    voter_notes_count = serializers.IntegerField()

    def get_student_fio(self, obj):
        return str(obj['application'].student)

    def get_average_grade(self, obj):
        grades = getattr(obj['application'], 'grades', None)
        return grades.average_grade if grades else 0.0


class VotingApplicationDetailSerializer(VotingApplicationListSerializer):
    comm_student = serializers.CharField(source='application.comm_student')
    minor_documents = serializers.CharField(source='application.minor_documents')
    grades = serializers.SerializerMethodField()
    benefits = serializers.SerializerMethodField()
    transfer_info = serializers.SerializerMethodField()
    voter_notes = serializers.SerializerMethodField()
    my_commission_note = serializers.CharField(allow_null=True)

    def get_voter_notes(self, obj):
        return ApplicationNoteSerializer(obj['voter_notes'], many=True).data

    def get_grades(self, obj):
        grades = getattr(obj['application'], 'grades', None)
        if not grades:
            return None
        return GradesSerializer(grades).data

    def get_benefits(self, obj):
        return BenefitSerializer(obj['application'].benefits, many=True).data

    def get_transfer_info(self, obj):
        transfer = getattr(obj['application'], 'transfer_info', None)
        if not transfer:
            return None
        return TransferSerializer(transfer).data


class ProposedResultSerializer(serializers.Serializer):
    application_id = serializers.IntegerField()
    reg_number = serializers.CharField()
    student_fio = serializers.CharField()
    potok_name = serializers.CharField()
    votes_for = serializers.IntegerField()
    votes_against = serializers.IntegerField()
    proposed_verdict = serializers.CharField(allow_null=True)
    proposed_verdict_label = serializers.CharField(allow_null=True)
    proposed_reason = serializers.CharField(allow_null=True)


class CommissionApplicationResultSerializer(serializers.Serializer):
    application_id = serializers.IntegerField()
    reg_number = serializers.CharField()
    student_fio = serializers.CharField()
    potok_name = serializers.CharField()
    votes_for = serializers.IntegerField()
    votes_against = serializers.IntegerField()
    proposed_verdict = serializers.CharField()
    proposed_verdict_label = serializers.CharField()
    proposed_reason = serializers.CharField()
    verdict = serializers.CharField(allow_null=True)
    verdict_label = serializers.CharField(allow_null=True)
    comm_verdict = serializers.CharField(allow_blank=True)


class CommissionVerdictUpdateSerializer(serializers.Serializer):
    verdict = serializers.ChoiceField(choices=Application.Verdict.choices)
    comm_verdict = serializers.CharField(required=False, allow_blank=True, default='')