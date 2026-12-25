from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0064_testparameter_age_sex_ranges'),
    ]

    operations = [
        migrations.AddField(
            model_name='testparameter',
            name='reference_range_visible',
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text='Which ranges print on the report format: newborn, child, male, female, adult.',
            ),
        ),
    ]
