from django.db import migrations, models


def forward_map_status_verdict(apps, schema_editor):
    Application = apps.get_model("applications", "Application")

    status_map = {
        "pending": "pk_filled",
        "in_review": "directors_review",
        "considered": "archived",
        "rejected": "archived",
    }
    verdict_map = {
        "accepted": "enroll",
        "rejected": "reject",
        "in_review": "other",
    }

    for app in Application.objects.all().only("id", "status", "verdict"):
        changed = False
        new_status = status_map.get(app.status)
        if new_status and new_status != app.status:
            app.status = new_status
            changed = True

        new_verdict = verdict_map.get(app.verdict)
        if new_verdict and new_verdict != app.verdict:
            app.verdict = new_verdict
            changed = True

        if changed:
            app.save(update_fields=["status", "verdict"])


def backward_map_status_verdict(apps, schema_editor):
    Application = apps.get_model("applications", "Application")

    status_map = {
        "pk_filled": "pending",
        "directors_review": "in_review",
        "archived": "considered",
    }
    verdict_map = {
        "enroll": "accepted",
        "reject": "rejected",
        "other": "in_review",
    }

    for app in Application.objects.all().only("id", "status", "verdict"):
        changed = False
        new_status = status_map.get(app.status)
        if new_status and new_status != app.status:
            app.status = new_status
            changed = True

        new_verdict = verdict_map.get(app.verdict)
        if new_verdict and new_verdict != app.verdict:
            app.verdict = new_verdict
            changed = True

        if changed:
            app.save(update_fields=["status", "verdict"])


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0003_benefittype_and_verdict_choices"),
    ]

    operations = [
        migrations.RunPython(forward_map_status_verdict, backward_map_status_verdict),
        migrations.AlterField(
            model_name="application",
            name="status",
            field=models.CharField(
                choices=[
                    ("pk_filled", "ПК заполнила"),
                    ("directors_review", "Директора смотрят"),
                    ("archived", "Архив"),
                ],
                max_length=20,
                verbose_name="Статус",
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="verdict",
            field=models.CharField(
                blank=True,
                choices=[
                    ("enroll", "Зачислить"),
                    ("reject", "Отказать"),
                    ("other", "Другое"),
                ],
                max_length=32,
                verbose_name="Вердикт",
            ),
        ),
    ]

