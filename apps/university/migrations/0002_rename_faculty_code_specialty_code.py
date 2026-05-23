from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('university', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='specialty',
            old_name='faculty_code',
            new_name='specialty_code',
        ),
    ]
