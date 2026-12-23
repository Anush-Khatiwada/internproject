from django.db import migrations


def sync_user_roles(apps, schema_editor):
    Professional = apps.get_model("professionals", "Professional")
    User = apps.get_model("accounts", "User")
    database = schema_editor.connection.alias

    verified_user_ids = Professional.objects.using(database).filter(
        verification_status="verified",
    ).values_list("user_id", flat=True)
    User.objects.using(database).filter(
        pk__in=verified_user_ids,
        role="user",
    ).update(role="professional")

    unverified_user_ids = Professional.objects.using(database).exclude(
        verification_status="verified",
    ).values_list("user_id", flat=True)
    User.objects.using(database).filter(
        pk__in=unverified_user_ids,
        role="professional",
    ).update(role="user")


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
        ("professionals", "0002_alter_professional_verification_status"),
    ]

    operations = [
        migrations.RunPython(sync_user_roles, migrations.RunPython.noop),
    ]
