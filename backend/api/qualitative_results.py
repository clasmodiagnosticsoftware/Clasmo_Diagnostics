"""Positive / Negative results for rapid and qualitative tests."""

import re

POSITIVE_NEGATIVE_UNIT = 'Negative / Positive'

QUALITATIVE_TEST_KEYS = {
    'hiv 1 2 antibody rapid',
    'triple h rapid hiv hbs ag hcv',
    'hepatitis b surface antigen hbs ag rapid',
    'troponin t',
    'troponin i qualitative',
    'dengue igg igm ns1 rapid',
    'stool for occult blood',
    'hepatitis c virus hcv rapid',
}


def normalize_test_name(name):
    text = (name or '').casefold().replace('hbsag', 'hbs ag')
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    return ' '.join(text.split())


def is_qualitative_test_name(name):
    return normalize_test_name(name) in QUALITATIVE_TEST_KEYS


def is_positive_negative_unit(unit):
    text = ' '.join((unit or '').casefold().replace('/', ' ').split())
    return text == 'negative positive'


def parameter_is_positive_negative(parameter):
    if parameter is None:
        return False
    if is_positive_negative_unit(getattr(parameter, 'unit', '')):
        return True
    test = getattr(parameter, 'test', None)
    if test is not None:
        return is_qualitative_test_name(getattr(test, 'name', ''))
    test_id = getattr(parameter, 'test_id', None)
    if not test_id:
        return False
    from .models import Test
    name = Test.objects.filter(pk=test_id).values_list('name', flat=True).first()
    return is_qualitative_test_name(name)


def apply_positive_negative_definition(queryset):
    return queryset.update(
        unit=POSITIVE_NEGATIVE_UNIT,
        reference_range_male='',
        reference_range_female='',
        reference_range_child='',
        reference_range_adult='',
        reference_range_newborn='',
        reference_range_visible={},
        reference_range_display='',
        critical_low=None,
        critical_high=None,
    )
