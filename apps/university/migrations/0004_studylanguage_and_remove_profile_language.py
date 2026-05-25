import django.db.models.deletion
from django.db import migrations, models


def copy_profile_languages(apps, schema_editor):
    Profile = apps.get_model('university', 'Profile')
    StudyLanguage = apps.get_model('university', 'StudyLanguage')
    for profile in Profile.objects.all():
        if profile.language:
            StudyLanguage.objects.get_or_create(
                profile_id=profile.pk,
                language=profile.language,
            )


def restore_profile_languages(apps, schema_editor):
    Profile = apps.get_model('university', 'Profile')
    StudyLanguage = apps.get_model('university', 'StudyLanguage')
    for profile in Profile.objects.all():
        study_language = (
            StudyLanguage.objects.filter(profile_id=profile.pk).order_by('pk').first()
        )
        profile.language = study_language.language if study_language else 'ru'
        profile.save(update_fields=['language'])


class Migration(migrations.Migration):

    dependencies = [
        ('university', '0003_alter_specialty_specialty_code'),
    ]

    operations = [
        migrations.CreateModel(
            name='StudyLanguage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('language', models.CharField(choices=[('ru', 'Русский'), ('en', 'Английский'), ('other', 'Другой')], max_length=10, verbose_name='язык')),
                ('profile', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='study_languages', to='university.profile', verbose_name='профиль')),
            ],
            options={
                'verbose_name': 'язык обучения',
                'verbose_name_plural': 'языки обучения',
                'constraints': [models.UniqueConstraint(fields=('profile', 'language'), name='university_studylanguage_profile_language_unique')],
            },
        ),
        migrations.RunPython(copy_profile_languages, restore_profile_languages),
        migrations.RemoveField(
            model_name='profile',
            name='language',
        ),
    ]
