from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0063_testparameter_formula'),
    ]

    operations = [
        migrations.AlterField(
            model_name='testparameter',
            name='reference_range_male',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AlterField(
            model_name='testparameter',
            name='reference_range_female',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AlterField(
            model_name='testparameter',
            name='reference_range_child',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='testparameter',
            name='reference_range_adult',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='testparameter',
            name='reference_range_newborn',
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
