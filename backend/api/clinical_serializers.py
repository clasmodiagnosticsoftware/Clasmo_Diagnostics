from rest_framework import serializers

from .calculated_parameters import calculated_value_updates
from .clinical_utils import calculate_flag, select_reference_range
from .models import Patient, Registration, Report, ReportValue, Test, TestParameter
from .parameter_sync import sync_parameter_after_save


def enriched_report_values(report, parameters, patient):
    """Merge stored values with calculated parameters for display / print / download."""
    param_list = list(parameters or [])
    if not param_list:
        return ReportValueSerializer(
            report.values.select_related('parameter__test').all(),
            many=True,
            context={'patient': patient},
        ).data

    stored = {
        row.parameter_id: row.value
        for row in report.values.select_related('parameter__test').filter(
            parameter_id__in=[parameter.id for parameter in param_list],
        )
    }
    updates = calculated_value_updates(param_list, stored)
    merged = dict(stored)
    for param_id, calculated in updates.items():
        # Keep the result saved from the entry screen. A second pass can round
        # differently and change the printed number.
        if str(stored.get(param_id) or '').strip():
            continue
        if calculated:
            merged[param_id] = calculated
        elif param_id in updates:
            merged.pop(param_id, None)

    param_by_id = {parameter.id: parameter for parameter in param_list}
    existing_by_param = {
        row.parameter_id: row
        for row in report.values.select_related('parameter__test').filter(
            parameter_id__in=merged.keys(),
        )
    }

    payload = []
    for param_id, value in merged.items():
        if not str(value or '').strip():
            continue
        parameter = param_by_id.get(param_id)
        if parameter is None:
            continue
        existing = existing_by_param.get(param_id)
        flag = calculate_flag(value, parameter, patient)
        payload.append({
            'id': existing.id if existing else None,
            'parameter': param_id,
            'parameter_name': parameter.parameter_name,
            'unit': parameter.unit or '',
            'method': parameter.method or '',
            'sample_type': parameter.test.sample_type or '',
            'test_id': parameter.test_id,
            'test_name': parameter.test.name,
            'value': value,
            'locked': existing.locked if existing else False,
            'flag': flag,
            'source': existing.source if existing else 'manual',
            'reference_range': select_reference_range(parameter, patient),
            'reference_range_male': parameter.reference_range_male,
            'reference_range_female': parameter.reference_range_female,
            'reference_range_child': parameter.reference_range_child,
            'reference_range_adult': parameter.reference_range_adult,
            'reference_range_newborn': parameter.reference_range_newborn,
            'reference_range_visible': parameter.reference_range_visible or {},
            'reference_range_display': parameter.reference_range_display,
            'critical_low': parameter.critical_low,
            'critical_high': parameter.critical_high,
            'report_note': parameter.test.report_note or '',
            'report_comments': parameter.test.report_comments or '',
            'clinical_significance': parameter.test.clinical_significance or '',
            'report_extra_sections': parameter.test.report_extra_sections or {},
        })

    payload.sort(
        key=lambda row: (
            row.get('test_name') or '',
            param_by_id[row['parameter']].sort_order,
            row.get('parameter_name') or '',
        ),
    )
    return payload


class TestParameterSerializer(serializers.ModelSerializer):
    test_name = serializers.CharField(source='test.name', read_only=True)
    sample_type = serializers.CharField(source='test.sample_type', read_only=True)
    report_note = serializers.CharField(source='test.report_note', read_only=True)
    report_comments = serializers.CharField(source='test.report_comments', read_only=True)
    clinical_significance = serializers.CharField(source='test.clinical_significance', read_only=True)
    report_extra_sections = serializers.JSONField(source='test.report_extra_sections', read_only=True)

    class Meta:
        model = TestParameter
        fields = [
            'id', 'test', 'test_name', 'sample_type', 'parameter_name', 'unit',
            'reference_range_male', 'reference_range_female', 'reference_range_child',
            'reference_range_adult', 'reference_range_newborn',
            'reference_range_visible',
            'reference_range_display',
            'critical_low', 'critical_high', 'sample_value', 'method', 'formula', 'analyzer_code', 'sort_order',
            'report_note', 'report_comments', 'clinical_significance', 'report_extra_sections',
            'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']

    def create(self, validated_data):
        parameter = super().create(validated_data)
        sync_parameter_after_save(parameter, created=True)
        parameter.refresh_from_db()
        return parameter

    def update(self, instance, validated_data):
        parameter = super().update(instance, validated_data)
        sync_parameter_after_save(parameter, created=False)
        return parameter


class ReportValueSerializer(serializers.ModelSerializer):
    parameter_name = serializers.CharField(source='parameter.parameter_name', read_only=True)
    unit = serializers.CharField(source='parameter.unit', read_only=True)
    method = serializers.CharField(source='parameter.method', read_only=True)
    sample_type = serializers.CharField(source='parameter.test.sample_type', read_only=True)
    test_id = serializers.IntegerField(source='parameter.test_id', read_only=True)
    test_name = serializers.CharField(source='parameter.test.name', read_only=True)
    reference_range = serializers.SerializerMethodField()
    reference_range_male = serializers.CharField(source='parameter.reference_range_male', read_only=True)
    reference_range_female = serializers.CharField(source='parameter.reference_range_female', read_only=True)
    reference_range_child = serializers.CharField(source='parameter.reference_range_child', read_only=True)
    reference_range_adult = serializers.CharField(source='parameter.reference_range_adult', read_only=True)
    reference_range_newborn = serializers.CharField(source='parameter.reference_range_newborn', read_only=True)
    reference_range_visible = serializers.JSONField(source='parameter.reference_range_visible', read_only=True)
    reference_range_display = serializers.CharField(source='parameter.reference_range_display', read_only=True)
    critical_low = serializers.DecimalField(
        source='parameter.critical_low', max_digits=12, decimal_places=4,
        read_only=True, allow_null=True,
    )
    critical_high = serializers.DecimalField(
        source='parameter.critical_high', max_digits=12, decimal_places=4,
        read_only=True, allow_null=True,
    )
    report_note = serializers.CharField(source='parameter.test.report_note', read_only=True)
    report_comments = serializers.CharField(source='parameter.test.report_comments', read_only=True)
    clinical_significance = serializers.CharField(source='parameter.test.clinical_significance', read_only=True)
    report_extra_sections = serializers.JSONField(source='parameter.test.report_extra_sections', read_only=True)

    class Meta:
        model = ReportValue
        fields = [
            'id', 'parameter', 'parameter_name', 'unit', 'method', 'sample_type',
            'test_id', 'test_name', 'value', 'locked', 'flag', 'source', 'reference_range',
            'reference_range_male', 'reference_range_female', 'reference_range_child',
            'reference_range_adult', 'reference_range_newborn',
            'reference_range_visible',
            'reference_range_display', 'critical_low', 'critical_high',
            'report_note', 'report_comments', 'clinical_significance', 'report_extra_sections',
        ]

    def get_reference_range(self, obj):
        patient = self.context.get('patient')
        if patient:
            return select_reference_range(obj.parameter, patient)
        return obj.parameter.reference_range_male


class ReportSerializer(serializers.ModelSerializer):
    values = serializers.SerializerMethodField()
    lab_code = serializers.CharField(source='registration.lab_code', read_only=True)
    patient_name = serializers.CharField(source='registration.patient.patient_name', read_only=True)
    patient_gender = serializers.CharField(source='registration.patient.gender', read_only=True)
    patient_age = serializers.IntegerField(source='registration.patient.age_years', read_only=True)
    registration_status = serializers.CharField(source='registration.status', read_only=True)
    entered_by_name = serializers.CharField(source='entered_by.display_name', read_only=True, default='')
    verified_by_name = serializers.CharField(source='verified_by.display_name', read_only=True, default='')
    ordered_tests = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            'id', 'registration', 'lab_code', 'patient_name', 'patient_gender', 'patient_age',
            'registration_status', 'status', 'entered_by', 'entered_by_name',
            'verified_by', 'verified_by_name',
            'ordered_tests', 'values', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'status', 'entered_by', 'verified_by', 'created_at', 'updated_at',
        ]

    def get_ordered_tests(self, obj):
        return [
            {
                'id': rt.test_id,
                'name': rt.test.name,
                'sample_type': rt.test.sample_type or '',
                'report_note': rt.test.report_note or '',
                'report_comments': rt.test.report_comments or '',
                'clinical_significance': rt.test.clinical_significance or '',
                'report_extra_sections': rt.test.report_extra_sections or {},
            }
            for rt in obj.registration.tests.select_related('test').all()
        ]

    def get_values(self, obj):
        patient = self.context.get('patient') or obj.registration.patient
        parameters = self.context.get('parameters')
        if parameters is None:
            parameters = list(
                TestParameter.objects.filter(
                    test_id__in=obj.registration.tests.values_list('test_id', flat=True),
                    is_active=True,
                ).select_related('test'),
            )
        return enriched_report_values(obj, parameters, patient)


class ReportValueInputSerializer(serializers.Serializer):
    parameter_id = serializers.IntegerField()
    value = serializers.CharField(allow_blank=True, max_length=100)
    lock = serializers.BooleanField(required=False, default=False)
    unlock = serializers.BooleanField(required=False, default=False)


class ReportSubmitSerializer(serializers.Serializer):
    values = ReportValueInputSerializer(many=True)
    verify = serializers.BooleanField(required=False, default=False)

    def validate_values(self, value_list):
        if not value_list:
            raise serializers.ValidationError('At least one result value is required.')
        return value_list


class RegistrationLookupSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.patient_name', read_only=True)
    has_report = serializers.SerializerMethodField()
    report_status = serializers.SerializerMethodField()

    class Meta:
        model = Registration
        fields = ['id', 'lab_code', 'patient_name', 'status', 'has_report', 'report_status']

    def get_has_report(self, obj):
        return hasattr(obj, 'clinical_report')

    def get_report_status(self, obj):
        if hasattr(obj, 'clinical_report'):
            return obj.clinical_report.status
        return None
