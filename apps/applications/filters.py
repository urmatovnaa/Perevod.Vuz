import django_filters
from apps.applications.models import Application
from apps.university.models import Potok, EducationLevel 

class ApplicationFilter(django_filters.FilterSet):
    study_form = django_filters.ChoiceFilter(
        field_name='potok__study_form',
        choices=Potok._meta.get_field('study_form').choices,
        label='Форма обучения'
    )
    
    education_level = django_filters.ModelChoiceFilter(
        field_name='potok__profile__specialty__education_level',
        queryset=EducationLevel.objects.all(),
        to_field_name='id',  # Фильтровать по ID
        label='Уровень образования'
    )

    class Meta:
        model = Application
        fields = [
            'status',
            'type_application',
            'financial_form',
            'potok',
            'voting_session',
            'study_form',        
            'education_level',   
        ]