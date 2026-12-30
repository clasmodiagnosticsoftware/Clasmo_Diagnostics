"""Keep one parameter definition in sync across every test that uses it."""

from django.utils import timezone

from .models import TestParameter
from .qualitative_results import parameter_is_positive_negative

SHARED_PARAMETER_FIELDS = (
    'unit',
    'method',
    'reference_range_male',
    'reference_range_female',
    'reference_range_child',
    'reference_range_adult',
    'reference_range_newborn',
    'reference_range_visible',
    'reference_range_display',
    'critical_low',
    'critical_high',
)


def matching_parameters(parameter):
    name = (getattr(parameter, 'parameter_name', None) or '').strip()
    if not name or not getattr(parameter, 'pk', None):
        return TestParameter.objects.none()
    source_qualitative = parameter_is_positive_negative(parameter)
    matches = TestParameter.objects.filter(parameter_name__iexact=name).exclude(pk=parameter.pk).select_related('test')
    same_kind_ids = [
        row.id
        for row in matches
        if parameter_is_positive_negative(row) == source_qualitative
    ]
    return TestParameter.objects.filter(pk__in=same_kind_ids)


def parameter_definition_is_blank(parameter):
    for field in SHARED_PARAMETER_FIELDS:
        value = getattr(parameter, field, None)
        if field == 'reference_range_visible':
            if value:
                return False
            continue
        if value not in (None, ''):
            return False
    return True


def shared_parameter_values(parameter):
    return {field: getattr(parameter, field) for field in SHARED_PARAMETER_FIELDS}


def sync_parameter_definition(parameter):
    """Copy unit, method, and reference ranges to every other copy of this parameter."""
    if parameter is None or not getattr(parameter, 'pk', None):
        return 0
    updates = shared_parameter_values(parameter)
    updates['updated_at'] = timezone.now()
    return matching_parameters(parameter).update(**updates)


def adopt_existing_parameter_definition(parameter):
    """When a new blank copy is added, reuse the definition already stored elsewhere."""
    sibling = matching_parameters(parameter).order_by('id').first()
    if sibling is None or not parameter_definition_is_blank(parameter):
        return parameter
    for field, value in shared_parameter_values(sibling).items():
        setattr(parameter, field, value)
    parameter.save(update_fields=[*SHARED_PARAMETER_FIELDS, 'updated_at'])
    return parameter


def sync_parameter_after_save(parameter, *, created=False):
    if created:
        adopt_existing_parameter_definition(parameter)
        if parameter_definition_is_blank(parameter):
            return 0
    return sync_parameter_definition(parameter)
