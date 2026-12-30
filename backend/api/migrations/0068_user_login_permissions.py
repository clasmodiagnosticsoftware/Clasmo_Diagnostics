from django.db import migrations, models

from api.role_permissions import merge_role_permissions


def fill_role_feature_defaults(apps, schema_editor):
    LabRole = apps.get_model('api', 'LabRole')
    for role in LabRole.objects.all():
        role.permissions = merge_role_permissions(role.code, role.permissions)
        role.save(update_fields=['permissions'])


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0067_qualitative_clear_reference_sections'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='permissions',
            field=models.JSONField(blank=True, default=dict, help_text='Per-login feature ticks. Used when permissions_customized is true.'),
        ),
        migrations.AddField(
            model_name='user',
            name='permissions_customized',
            field=models.BooleanField(default=False, help_text='When true, this login uses its own feature ticks instead of the role defaults.'),
        ),
        migrations.RunPython(fill_role_feature_defaults, migrations.RunPython.noop),
    ]
