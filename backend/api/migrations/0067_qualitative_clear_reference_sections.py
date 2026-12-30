import re

from django.db import migrations

from api.qualitative_results import is_qualitative_test_name

REFERENCE_HEADING = re.compile(r'^reference(\s+range)?$', re.I)


def clear_qualitative_reference_sections(apps, schema_editor):
    Test = apps.get_model('api', 'Test')
    for test in Test.objects.all().only('id', 'name', 'report_extra_sections'):
        if not is_qualitative_test_name(test.name):
            continue
        extra = test.report_extra_sections
        if not isinstance(extra, dict) or not extra:
            continue
        cleaned = {
            heading: text
            for heading, text in extra.items()
            if not REFERENCE_HEADING.match(str(heading).strip())
        }
        if cleaned != extra:
            test.report_extra_sections = cleaned
            test.save(update_fields=['report_extra_sections'])


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0066_qualitative_positive_negative'),
    ]

    operations = [
        migrations.RunPython(clear_qualitative_reference_sections, migrations.RunPython.noop),
    ]
