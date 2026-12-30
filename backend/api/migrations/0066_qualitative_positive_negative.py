from django.db import migrations

from api.qualitative_results import apply_positive_negative_definition, is_qualitative_test_name


def set_qualitative_results(apps, schema_editor):
    Test = apps.get_model('api', 'Test')
    TestParameter = apps.get_model('api', 'TestParameter')
    test_ids = [
        test.id
        for test in Test.objects.all().only('id', 'name')
        if is_qualitative_test_name(test.name)
    ]
    if test_ids:
        apply_positive_negative_definition(TestParameter.objects.filter(test_id__in=test_ids))


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0065_testparameter_reference_range_visible'),
    ]

    operations = [
        migrations.RunPython(set_qualitative_results, migrations.RunPython.noop),
    ]
