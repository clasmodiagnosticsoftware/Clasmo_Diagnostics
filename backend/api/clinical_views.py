from .utils import get_lab_config
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .clinical_permissions import (
    IsAdmin,
    IsPathologistOrAdmin,
    TestParameterPermission,
)
from .clinical_serializers import (
    ReportSerializer,
    ReportSubmitSerializer,
    TestParameterSerializer,
)
from .calculated_parameters import calculated_value_updates
from .clinical_utils import (
    calculate_flag,
    clip_reference_range,
    compose_reference_range_display,
    is_detailed_reference_block,
    normalize_reference_visibility,
    patient_details_payload,
)
from .franchise_scope import scope_registrations_for_user
from .models import Registration, RegistrationTest, Report, ReportValue, Test, TestParameter, User
from .parameter_import import (
    build_sample_report_payload,
    build_template_csv,
    generate_default_parameters,
    import_parameters_from_csv_text,
    sample_report_coverage,
)
from .parameter_sync import sync_parameter_after_save
from .wallet_service import WalletError, assert_can_release_report


def _scoped_registration(user, registration_id):
    return get_object_or_404(
        scope_registrations_for_user(
            user,
            Registration.objects.select_related('patient').prefetch_related('tests__test'),
        ),
        pk=registration_id,
    )


class TestParameterListCreateView(generics.ListCreateAPIView):
    serializer_class = TestParameterSerializer
    permission_classes = [TestParameterPermission]

    def get_queryset(self):
        qs = TestParameter.objects.select_related('test').all()
        test_id = self.request.query_params.get('test_id', '').strip()
        search = self.request.query_params.get('search', '').strip()
        active_only = self.request.query_params.get('active_only', 'true').lower()

        if test_id:
            qs = qs.filter(test_id=test_id)
        if search:
            qs = qs.filter(
                Q(parameter_name__icontains=search) | Q(test__name__icontains=search)
            )
        if active_only in ('true', '1', 'yes'):
            qs = qs.filter(is_active=True)
        return qs.order_by('test__name', 'sort_order', 'parameter_name')


class TestParameterDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = TestParameter.objects.select_related('test')
    serializer_class = TestParameterSerializer
    permission_classes = [TestParameterPermission]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()


def _patient_details_payload(registration):
    return patient_details_payload(registration)


ENTER_RESULT_ROLES = {
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_TECHNICIAN,
    User.ROLE_PATHOLOGIST,  # may correct values during cross-verification
}


class ReportDetailView(APIView):
    """GET and POST /api/reports/{registration_id}/"""

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]

    def get(self, request, registration_id):
        registration = _scoped_registration(request.user, registration_id)
        report = Report.objects.filter(registration=registration).select_related(
            'entered_by', 'verified_by', 'registration__patient'
        ).prefetch_related(
            'values__parameter__test'
        ).first()

        if not report:
            parameters = self._parameters_for_registration(registration)
            return Response({
                'registration': registration_id,
                'lab_code': registration.lab_code,
                'patient_name': registration.patient.patient_name,
                'patient_gender': registration.patient.gender,
                'patient_age': registration.patient.age_years,
                'patient_details': _patient_details_payload(registration),
                'status': Report.STATUS_PENDING,
                'registration_status': registration.status,
                'ordered_tests': [
                    {
                        'id': rt.test_id,
                        'name': rt.test.name,
                        'sample_type': rt.test.sample_type or '',
                        'report_note': rt.test.report_note or '',
                        'report_comments': rt.test.report_comments or '',
                        'clinical_significance': rt.test.clinical_significance or '',
                        'report_extra_sections': rt.test.report_extra_sections or {},
                    }
                    for rt in registration.tests.select_related('test').all()
                ],
                'values': [],
                'parameters': TestParameterSerializer(
                    parameters, many=True, context={'request': request}
                ).data,
            })

        parameters = list(self._parameters_for_registration(registration))
        serializer = ReportSerializer(
            report,
            context={'patient': registration.patient, 'parameters': parameters},
        )
        data = serializer.data
        data['patient_details'] = _patient_details_payload(registration)
        data['parameters'] = TestParameterSerializer(
            parameters,
            many=True,
        ).data
        # Franchise accounts only receive result values after pathologist approval.
        if (
            request.user.role in User.FRANCHISE_ROLES
            and data.get('status') != Report.STATUS_VERIFIED
        ):
            data['values'] = []
            data['parameters'] = []
            data['release_pending'] = True
        return Response(data)

    @transaction.atomic
    def post(self, request, registration_id):
        if request.user.role not in ENTER_RESULT_ROLES:
            return Response(
                {'detail': 'Only lab clinical staff can enter or correct report values.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        registration = _scoped_registration(request.user, registration_id)

        if hasattr(registration, 'clinical_report') and registration.clinical_report.status == Report.STATUS_VERIFIED:
            return Response(
                {'detail': 'Verified reports cannot be modified.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submit_serializer = ReportSubmitSerializer(data=request.data)
        submit_serializer.is_valid(raise_exception=True)
        values_data = submit_serializer.validated_data['values']
        should_verify = submit_serializer.validated_data.get('verify', False)
        if get_lab_config().test_auto_approval:
            should_verify = True

        report, _ = Report.objects.get_or_create(
            registration=registration,
            defaults={'status': Report.STATUS_PENDING},
        )

        if report.status == Report.STATUS_VERIFIED:
            return Response(
                {'detail': 'Verified reports cannot be modified.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        patient = registration.patient
        valid_parameter_ids = set(
            self._parameters_for_registration(registration).values_list('id', flat=True)
        )

        can_override_lock = request.user.role in {
            User.ROLE_SUPER_ADMIN,
            User.ROLE_ADMIN,
            User.ROLE_PATHOLOGIST,
        }
        for item in values_data:
            param_id = item['parameter_id']
            if param_id not in valid_parameter_ids:
                return Response(
                    {'detail': f'Parameter {param_id} is not part of this registration.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            parameter = TestParameter.objects.get(pk=param_id)
            existing = ReportValue.objects.filter(report=report, parameter=parameter).first()
            if item.get('unlock'):
                if not existing:
                    return Response(
                        {'detail': f'No saved result for {parameter.parameter_name}.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if existing.locked:
                    existing.locked = False
                    existing.save(update_fields=['locked'])
                continue
            if existing and existing.locked and existing.value != item['value'] and not can_override_lock:
                return Response(
                    {'detail': f'{parameter.parameter_name} is locked and cannot be changed.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            flag = calculate_flag(item['value'], parameter, patient)
            row, _created = ReportValue.objects.update_or_create(
                report=report,
                parameter=parameter,
                defaults={'value': item['value'], 'flag': flag},
            )
            if item.get('lock'):
                if not row.locked:
                    row.locked = True
                    row.save(update_fields=['locked'])

        ordered_parameters = list(self._parameters_for_registration(registration))
        stored_values = {
            row.parameter_id: row.value
            for row in ReportValue.objects.filter(
                report=report,
                parameter_id__in=[parameter.id for parameter in ordered_parameters],
            )
        }
        for parameter_id, calculated in calculated_value_updates(ordered_parameters, stored_values).items():
            parameter = next(item for item in ordered_parameters if item.id == parameter_id)
            # The entry screen already submitted the calculated result. Replacing
            # it here is what made the printed report disagree with that screen.
            if str(stored_values.get(parameter_id) or '').strip():
                continue
            if not calculated:
                continue
            flag = calculate_flag(calculated, parameter, patient)
            ReportValue.objects.update_or_create(
                report=report,
                parameter=parameter,
                defaults={'value': calculated, 'flag': flag},
            )

        report.entered_by = request.user
        report.status = Report.STATUS_ENTERED
        report.save(update_fields=['entered_by', 'status', 'updated_at'])

        if should_verify:
            if request.user.role not in {User.ROLE_SUPER_ADMIN, User.ROLE_ADMIN, User.ROLE_PATHOLOGIST}:
                return Response(
                    {'detail': 'Only pathologists or admins can verify reports.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            try:
                assert_can_release_report(registration)
            except WalletError as exc:
                return Response(
                    {exc.field or 'detail': exc.message},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            report.verified_by = request.user
            report.status = Report.STATUS_VERIFIED
            report.save(update_fields=['verified_by', 'status', 'updated_at'])
            registration.status = Registration.STATUS_RESULT_READY
            registration.save(update_fields=['status'])

        report.refresh_from_db()
        parameters = list(self._parameters_for_registration(registration))
        serializer = ReportSerializer(
            report,
            context={'patient': patient, 'parameters': parameters},
        )
        data = serializer.data
        data['patient_details'] = _patient_details_payload(registration)
        data['parameters'] = TestParameterSerializer(parameters, many=True).data
        data['parameters'] = TestParameterSerializer(
            self._parameters_for_registration(registration),
            many=True,
        ).data
        return Response(data, status=status.HTTP_200_OK)

    def _parameters_for_registration(self, registration):
        test_ids = registration.tests.values_list('test_id', flat=True)
        return TestParameter.objects.filter(
            test_id__in=test_ids, is_active=True
        ).select_related('test').order_by('test__name', 'parameter_name')


class PublicPatientReportView(APIView):
    """Public Test Quorum lookup: lab code + registered mobile returns a verified report."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        lab_code = str(request.data.get('lab_code', '')).strip()
        mobile = str(request.data.get('mobile', '')).strip()
        digits = ''.join(ch for ch in mobile if ch.isdigit())

        if not lab_code or len(digits) < 10:
            return Response(
                {'detail': 'Enter your lab code and 10-digit registered mobile number.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        registration = (
            Registration.objects.select_related('patient')
            .filter(lab_code__iexact=lab_code)
            .first()
        )
        patient_digits = ''
        if registration:
            patient_digits = ''.join(
                ch for ch in (registration.patient.mobile or '') if ch.isdigit()
            )
        if not registration or not patient_digits.endswith(digits[-10:]):
            return Response(
                {'detail': 'No record found for the given lab code and mobile number.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        report = (
            Report.objects.filter(
                registration=registration, status=Report.STATUS_VERIFIED
            )
            .select_related('verified_by')
            .prefetch_related('values__parameter__test')
            .first()
        )
        if not report:
            return Response(
                {'detail': 'Your report is not ready yet. Please check again later.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        patient = registration.patient
        values = ReportSerializer(report, context={'patient': patient}).data['values']
        tests = {}
        for row in values:
            tests.setdefault(row['test_name'], []).append(row)

        return Response({
            'lab_code': registration.lab_code,
            'patient_details': _patient_details_payload(registration),
            'verified_by': report.verified_by.display_name if report.verified_by else '',
            'reported_at': report.updated_at.strftime('%d-%b-%Y %I:%M %p'),
            'tests': [
                {'test_name': name, 'rows': rows}
                for name, rows in tests.items()
            ],
        })


class ReportVerifyView(APIView):
    permission_classes = [IsPathologistOrAdmin]

    @transaction.atomic
    def patch(self, request, registration_id):
        registration = _scoped_registration(request.user, registration_id)
        report = get_object_or_404(Report, registration=registration)

        if report.status == Report.STATUS_PENDING:
            return Response(
                {'detail': 'Cannot verify a report with no entered values.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            assert_can_release_report(registration)
        except WalletError as exc:
            return Response(
                {exc.field or 'detail': exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        report.verified_by = request.user
        report.status = Report.STATUS_VERIFIED
        report.save(update_fields=['verified_by', 'status', 'updated_at'])

        registration.status = Registration.STATUS_RESULT_READY
        registration.save(update_fields=['status'])

        serializer = ReportSerializer(
            report, context={'patient': registration.patient}
        )
        data = serializer.data
        data['patient_details'] = _patient_details_payload(registration)
        return Response(data)


class ReportPrintView(APIView):
    """Mark registration as Printed after a verified report is printed/released."""

    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, registration_id):
        registration = _scoped_registration(request.user, registration_id)
        report = Report.objects.filter(registration=registration).first()
        if not report or report.status != Report.STATUS_VERIFIED:
            return Response(
                {'detail': 'Only verified reports can be marked as printed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Franchise may print only after verification (already enforced above).
        registration.status = Registration.STATUS_PRINTED
        registration.save(update_fields=['status'])

        serializer = ReportSerializer(
            report, context={'patient': registration.patient}
        )
        data = serializer.data
        data['patient_details'] = _patient_details_payload(registration)
        data['registration_status'] = registration.status
        return Response(data)


class TestParameterImportTemplateView(APIView):
    """Download CSV template for bulk parameter import (optionally one row per catalog test)."""

    permission_classes = [IsAdmin]

    def get(self, request):
        include_tests = str(request.query_params.get('include_tests', '')).lower() in {
            '1', 'true', 'yes',
        }
        content = build_template_csv(include_tests=include_tests)
        filename = (
            'test_parameters_all_tests_template.csv'
            if include_tests
            else 'test_parameters_template.csv'
        )
        response = HttpResponse(content, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class TestParameterImportView(APIView):
    """Upload CSV to create/update TestParameter rows for many tests at once."""

    permission_classes = [IsAdmin]

    def post(self, request):
        dry_run = str(request.data.get('dry_run', '')).lower() in {'1', 'true', 'yes'}
        upload = request.FILES.get('file')
        raw_text = request.data.get('csv_text', '')

        if upload:
            try:
                text = upload.read().decode('utf-8-sig')
            except UnicodeDecodeError:
                return Response(
                    {'detail': 'Upload a UTF-8 CSV file.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        elif raw_text:
            text = str(raw_text)
        else:
            return Response(
                {'detail': 'Upload a CSV file or paste csv_text.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = import_parameters_from_csv_text(text, dry_run=dry_run)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_200_OK)


class SampleReportCoverageView(APIView):
    """How many catalog tests already have parameters for auto sample reports."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(sample_report_coverage())


class SampleReportAutoGenerateView(APIView):
    """Create one default parameter per test missing parameters (instant sample reports)."""

    permission_classes = [IsAdmin]

    def post(self, request):
        only_missing = str(request.data.get('only_missing', 'true')).lower() not in {
            '0', 'false', 'no',
        }
        limit_raw = request.data.get('limit')
        limit = None
        if limit_raw not in (None, ''):
            try:
                limit = max(1, int(limit_raw))
            except (TypeError, ValueError):
                return Response(
                    {'detail': 'limit must be an integer.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        result = generate_default_parameters(only_missing=only_missing, limit=limit)
        result['coverage'] = sample_report_coverage()
        return Response(result, status=status.HTTP_200_OK)


def _save_report_format(test, data):
    name = (data.get('test_name') or data.get('name') or '').strip()
    if not name:
        return None, Response({'detail': 'Enter a test name.'}, status=status.HTTP_400_BAD_REQUEST)
    sample_type = (data.get('sample_type') or '').strip() or (test.sample_type or 'SERUM')
    rows = data.get('parameters') or []
    cleaned = []
    for row in rows:
        pname = (row.get('parameter_name') or row.get('description') or '').strip()
        if not pname:
            continue
        cleaned.append((row, pname))
    if not cleaned:
        return None, Response(
            {'detail': 'Add at least one test description.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    test.name = name[:200]
    test.sample_type = sample_type[:150]
    test.clinical_significance = data.get('clinical_significance') or ''
    test.report_note = data.get('report_note') or ''
    extras = dict(test.report_extra_sections or {})
    interpretation = (data.get('interpretation') or '').strip()
    if interpretation:
        extras['INTERPRETATION'] = interpretation
    else:
        extras.pop('INTERPRETATION', None)
    test.report_extra_sections = extras
    comments = (data.get('report_comments') or '').strip()
    test.report_comments = comments or '~~End of report~~'
    if test.price is None:
        test.price = 0
    test.save()

    kept_ids = []
    for index, (row, pname) in enumerate(cleaned, start=1):
        male = clip_reference_range(row.get('reference_range_male'))
        female = clip_reference_range(row.get('reference_range_female'))
        child = clip_reference_range(row.get('reference_range_child'))
        adult = clip_reference_range(row.get('reference_range_adult'))
        newborn = clip_reference_range(row.get('reference_range_newborn'))
        legacy_ref = (row.get('reference_range') or row.get('reference_range_display') or '').strip()
        has_split_ranges = any(
            key in row
            for key in (
                'reference_range_male',
                'reference_range_female',
                'reference_range_child',
                'reference_range_adult',
                'reference_range_newborn',
            )
        )
        if not has_split_ranges and legacy_ref:
            male = clip_reference_range(legacy_ref)
            adult = adult or male

        param = None
        raw_id = row.get('id')
        if raw_id:
            param = TestParameter.objects.filter(pk=raw_id, test=test).first()
        if param is None:
            param = TestParameter.objects.filter(test=test, parameter_name=pname).first()

        existing_display = (param.reference_range_display if param else '') or ''
        visible = normalize_reference_visibility(row.get('reference_range_visible'))
        composed = compose_reference_range_display(
            newborn, child, male, female, adult, visible=visible,
        )
        if is_detailed_reference_block(existing_display) and visible is None:
            display = existing_display
        elif composed:
            display = composed
        else:
            display = '' if visible is not None else legacy_ref

        payload = {
            'parameter_name': pname[:200],
            'unit': (row.get('unit') or '')[:50],
            'method': (row.get('method') or '')[:100],
            'reference_range_male': male,
            'reference_range_female': female,
            'reference_range_child': child,
            'reference_range_adult': adult,
            'reference_range_newborn': newborn,
            'reference_range_visible': visible or {},
            'reference_range_display': display,
            'sample_value': row.get('sample_value') or '',
            'formula': (row.get('formula') or '').strip(),
            'sort_order': index,
            'is_active': True,
        }
        if param:
            for key, value in payload.items():
                setattr(param, key, value)
            param.save()
            sync_parameter_after_save(param, created=False)
        else:
            param = TestParameter.objects.create(test=test, **payload)
            sync_parameter_after_save(param, created=True)
        kept_ids.append(param.id)

    stale = TestParameter.objects.filter(test=test).exclude(id__in=kept_ids)
    for param in stale:
        if ReportValue.objects.filter(parameter=param).exists():
            if param.is_active:
                param.is_active = False
                param.save(update_fields=['is_active', 'updated_at'])
        else:
            param.delete()

    return {
        'id': test.id,
        'name': test.name,
        'sample_type': test.sample_type,
        'clinical_significance': test.clinical_significance,
        'report_note': test.report_note,
        'report_comments': test.report_comments,
        'report_extra_sections': test.report_extra_sections or {},
        'price': str(test.price or 0),
        'mrp': str(test.mrp or 0),
    }, None


class SampleReportFormatView(APIView):
    """Create or replace a catalog report format (letterhead uses these fields)."""

    permission_classes = [IsAdmin]

    def post(self, request):
        name = (request.data.get('test_name') or request.data.get('name') or '').strip()
        if not name:
            return Response({'detail': 'Enter a test name.'}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            test = Test.objects.create(
                name=name[:200],
                price=0,
                mrp=0,
                sample_type=(request.data.get('sample_type') or 'SERUM')[:150],
            )
            payload, error = _save_report_format(test, request.data)
            if error:
                transaction.set_rollback(True)
                return error
        return Response(payload, status=status.HTTP_201_CREATED)

    def put(self, request, pk):
        test = get_object_or_404(Test, pk=pk)
        with transaction.atomic():
            payload, error = _save_report_format(test, request.data)
            if error:
                return error
        return Response(payload)

    def delete(self, request, pk):
        test = get_object_or_404(Test, pk=pk)
        in_use = (
            RegistrationTest.objects.filter(test=test).exists()
            or ReportValue.objects.filter(parameter__test=test).exists()
        )
        with transaction.atomic():
            if in_use:
                test.is_active = False
                test.save(update_fields=['is_active'])
                TestParameter.objects.filter(test=test).update(is_active=False)
                return Response(
                    {
                        'detail': 'Test removed from catalog. Existing bookings and reports are unchanged.',
                        'archived': True,
                        'id': test.id,
                    },
                    status=status.HTTP_200_OK,
                )
            test.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SampleReportGeneratorView(APIView):
    """Auto sample-report JSON built from TestParameter rows (no per-test PDF needed)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        test_id = request.query_params.get('test_id', '').strip()
        test_ids = request.query_params.get('test_ids', '').strip()
        search = request.query_params.get('search', '').strip()
        missing_only = str(request.query_params.get('missing_only', '')).lower() in {
            '1', 'true', 'yes',
        }
        limit_raw = request.query_params.get('limit', '50')
        try:
            limit = min(max(1, int(limit_raw)), 200)
        except (TypeError, ValueError):
            limit = 50

        ordered_ids = None
        qs = Test.objects.all().order_by('name')
        if test_id:
            qs = qs.filter(pk=test_id)
        elif test_ids:
            ordered_ids = [int(x) for x in test_ids.split(',') if x.strip().isdigit()]
            qs = qs.filter(pk__in=ordered_ids)
        elif search:
            qs = qs.filter(Q(name__icontains=search) | Q(test_code__icontains=search))

        if missing_only:
            from django.db.models import Count
            qs = qs.annotate(
                active_params=Count('parameters', filter=Q(parameters__is_active=True))
            ).filter(active_params=0)

        if ordered_ids is not None:
            by_id = {test.id: test for test in qs}
            tests = [by_id[tid] for tid in ordered_ids if tid in by_id][:limit]
        else:
            tests = list(qs[:limit])
        reports = [build_sample_report_payload(test) for test in tests]
        return Response({
            'count': len(reports),
            'coverage': sample_report_coverage(),
            'reports': reports,
        })
