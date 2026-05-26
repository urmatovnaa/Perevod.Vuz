import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0004_update_application_status_and_verdict_choices"),
    ]

    operations = [
        migrations.AlterField(
            model_name="application",
            name="status",
            field=models.CharField(
                choices=[
                    ("pk_filled", "ПК заполнила"),
                    ("directors_review", "Директора смотрят"),
                    ("archived", "Архив"),
                ],
                default="pk_filled",
                max_length=20,
                verbose_name="Статус",
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="student",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="applications",
                to="students.student",
                verbose_name="Студент",
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="potok",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="potok_applications",
                to="university.potok",
                verbose_name="Поток",
            ),
        ),
        migrations.AlterField(
            model_name="benefit",
            name="type",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="linked_benefits",
                to="applications.benefittype",
                verbose_name="Тип льготы",
            ),
        ),
    ]
