
from django.db import migrations, models


def preserve_existing_skills(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    db_alias = schema_editor.connection.alias

    for profile in Profile.objects.using(db_alias).all():
        original_skill = profile.skills_legacy

        profile.skills = (
            [original_skill] if original_skill else []
        )

        profile.save(
            using=db_alias,
            update_fields=["skills"],
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_userreport"),
    ]

    operations = [
        # Preserve the original column temporarily.
        migrations.RenameField(
            model_name="profile",
            old_name="skills",
            new_name="skills_legacy",
        ),

        # Create the new multiple-skills column.
        migrations.AddField(
            model_name="profile",
            name="skills",
            field=models.JSONField(
                default=list,
                blank=True,
            ),
        ),

        # Transfer all existing selections.
        migrations.RunPython(preserve_existing_skills),

        # Remove legacy column after transfer.
        migrations.RemoveField(
            model_name="profile",
            name="skills_legacy",
        ),
    ]
