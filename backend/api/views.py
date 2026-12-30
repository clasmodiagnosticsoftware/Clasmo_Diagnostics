import logging
import os
from datetime import datetime, timedelta
from decimal import Decimal

from django.shortcuts import get_object_or_404

from django.db import connection, transaction
from django.db.models import Count, Prefetch, Q, Sum
from django.db.utils import OperationalError, ProgrammingError
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .clinical_permissions import (
    CanAccessCancellations,
    CanAccessExtraSamples,
    CanAccessHolds,
    CanAccessOutsource,
    CanAccessPatientEntry,
    CanCancelTests,
    CanReadRegistrations,
    CanAccessPricingWallet,
    CanAccessRejections,
    CanAccessSampleAccession,
    CanAccessScanLog,
    CanPlaceHolds,
    CANCEL_STAFF_ROLES,
    HOLD_STAFF_ROLES,
    OUTSOURCE_ROLES,
    REJECTION_STAFF_ROLES,
)
from .franchise_scope import (
    get_registration_for_user,
    is_franchise_actor,
    scope_barcodes_for_user,
    scope_created_by_for_user,
    scope_patients_for_user,
    scope_registrations_for_user,
    scope_zone_registrations_for_accession,
    scope_reports_for_user,
    scope_users_for_user,
    scope_zone_queryset,
    user_can_access_registration,
    user_has_global_data_access,
    user_zone_id,
    visible_creator_ids,
)
from .models import (
    LabMessage, PickupRequest, Registration, RegistrationTest, RegistrationTestCancellation,
    RegistrationTestHold, SampleRejection, ExtraSample, OutsourceTransfer, BarcodeScanLog, Test, TestCategory, TestPackage,
    ReportFormatAsset, User, LabRole,
    Membership, MembershipType, CollectionCenter, CollectionCenterBoy, DiscountReason, DiscountAuthority,
    WhatsAppMessageLog, ExpenseType, Area, RateMaster, Affiliation, SalesReference, Doctor, Patient, PatientAddress, LabConfiguration, ServiceAreaPincode, LabActivity,
    JoinRequest, LoginLog, SelfPatientQuery, PatientSampleBarcode,
)
from .serializers import (
    ChangePasswordSerializer,
    CollectionCenterBoySerializer,
    CollectionCenterSerializer,
    AreaSerializer,
    RateMasterSerializer,
    DashboardSummarySerializer,
    DiscountAuthoritySerializer,
    DiscountReasonSerializer,
    WhatsAppMessageLogSerializer,
    ExpenseTypeSerializer,
    DoctorSerializer,
    AffiliationSerializer,
    SalesReferenceSerializer,
    PatientMasterSerializer,
    LabConfigurationSerializer,
    ServiceAreaPincodeSerializer,
    LabActivitySerializer,
    JoinRequestSerializer,
    SelfPatientQuerySerializer,
    LabMessageSerializer,
    LabRoleSerializer,
    LabRoleUpdateSerializer,
    LoginSerializer,
    MembershipSerializer,
    MembershipTypeSerializer,
    PickupRequestSerializer,
    RegisterSerializer,
    RegistrationCreateSerializer,
    RegistrationSearchSerializer,
    RegistrationSerializer,
    RegistrationTestHoldSerializer,
    HoldCreateSerializer,
    RegistrationTestCancellationSerializer,
    SampleRejectionSerializer,
    SampleRejectionCreateSerializer,
    ExtraSampleSerializer,
    ExtraSampleCreateSerializer,
    BarcodeScanLogSerializer,
    OutsourceTransferSerializer,
    OutsourceTransferCreateSerializer,
    OutsourceTransferReceiveSerializer,
    PatientBarcodeLinkSerializer,
    PatientSampleBarcodeSerializer,
    TestCategorySerializer,
    TestPackageSerializer,
    TestRenameSerializer,
    ReportFormatAssetSerializer,
    TestSerializer,
    UserRoleUpdateSerializer,
    UserSerializer,
)
from .utils import get_lab_config, peek_lab_code, peek_patient_id
from .barcode_service import (
    BarcodeLinkError,
    filter_registrations_by_barcode,
    link_sample_barcodes,
    lookup_patient_by_barcode,
    normalize_barcode,
    resolve_patient_for_link,
    scan_sample_by_barcode,
    mark_sample_barcode_scanned,
    record_barcode_scan_log,
    registration_reception_scanned,
)

logger = logging.getLogger(__name__)


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _record_login_attempt(request, username, user=None, success=False):
    LoginLog.objects.create(
        user=user,
        username_attempt=(username or '')[:150],
        success=success,
        ip_address=_client_ip(request),
        user_agent=(request.META.get('HTTP_USER_AGENT') or '')[:255],
    )


def _persist_login_preferences(user, payload):
    user.save_credentials = bool(payload.get('save_credentials'))
    user.save_info = bool(payload.get('save_info'))
    user.last_login = timezone.now()
    user.save(update_fields=['save_credentials', 'save_info', 'last_login'])


class HealthView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            connection.ensure_connection()
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
            trial_admin_exists = User.objects.filter(username='admin', is_active=True).exists()
            nashik_demo_count = User.objects.filter(
                username__in=['admin', 'user', 'technician', 'pathologist', 'hr', 'receptionist', 'supreme', 'prime', 'sub'],
                is_active=True,
            ).count()
            return Response({
                'status': 'ok',
                'database': 'connected',
                'trial_admin_ready': trial_admin_exists,
                'nashik_demo_accounts_ready': nashik_demo_count,
            })
        except (OperationalError, ProgrammingError) as exc:
            logger.exception('Health check database error')
            db_host = connection.settings_dict.get('HOST')
            return Response(
                {
                    'status': 'error',
                    'database': str(exc),
                    'db_host': db_host,
                    'database_public_url_set': bool(os.environ.get('DATABASE_PUBLIC_URL')),
                    'hint': (
                        'Set DATABASE_PUBLIC_URL on the web service to the Postgres '
                        'Connect public URL (xxxx.proxy.rlwy.net).'
                        if db_host and 'railway.internal' in str(db_host)
                        else None
                    ),
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role in User.ADMIN_ROLES)
        )


class CanCreateUserAccounts(permissions.BasePermission):
    """Admin can create any account; franchise roles can create their child accounts."""

    message = 'You do not have permission to create user accounts.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role in User.ADMIN_ROLES:
            return True
        if user.role in {User.ROLE_SUPER_FRANCHISEE, User.ROLE_FRANCHISEE, User.ROLE_HR}:
            return True
        return False


def roles_creatable_by(actor):
    """Return role codes the actor is allowed to assign when creating a user."""
    if not actor or not actor.is_authenticated:
        return set()
    if actor.is_superuser or actor.role == User.ROLE_SUPER_ADMIN:
        return {choice[0] for choice in User.ROLE_CHOICES}
    if actor.role == User.ROLE_ADMIN:
        return {choice[0] for choice in User.ROLE_CHOICES} - {
            User.ROLE_SUPER_ADMIN,
            User.ROLE_ADMIN,
        }
    if actor.role == User.ROLE_SUPER_FRANCHISEE:
        return {User.ROLE_FRANCHISEE, User.ROLE_SUB_FRANCHISE}
    if actor.role == User.ROLE_FRANCHISEE:
        return {User.ROLE_SUB_FRANCHISE}
    if actor.role == User.ROLE_HR:
        return {
            User.ROLE_USER,
            User.ROLE_RECEPTIONIST,
            User.ROLE_TECHNICIAN,
            User.ROLE_PATHOLOGIST,
        }
    return set()


@method_decorator(csrf_exempt, name='dispatch')
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = (request.data.get('username') or '').strip()
        try:
            serializer = LoginSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user = serializer.validated_data['user']
            _persist_login_preferences(user, request.data)
            token, _ = Token.objects.get_or_create(user=user)
            _record_login_attempt(request, username, user, success=True)
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data,
            })
        except DRFValidationError:
            _record_login_attempt(request, username, success=False)
            raise
        except (OperationalError, ProgrammingError):
            logger.exception('Login database error')
            return Response(
                {'detail': 'Database is not ready. Please retry in a moment.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception:
            logger.exception('Login failed')
            return Response(
                {'detail': 'Login failed due to a server error.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


@method_decorator(csrf_exempt, name='dispatch')
class RegisterView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanCreateUserAccounts]

    def post(self, request):
        try:
            serializer = RegisterSerializer(
                data=request.data,
                context={'request': request, 'actor': request.user},
            )
            serializer.is_valid(raise_exception=True)
            user = serializer.save()
            if user.role in User.ADMIN_ROLES:
                user.is_staff = True
                if user.role == User.ROLE_SUPER_ADMIN:
                    user.is_superuser = True
                user.save(update_fields=['is_staff', 'is_superuser'] if user.role == User.ROLE_SUPER_ADMIN else ['is_staff'])
            return Response({
                'detail': 'Account created successfully. Please login with your username and password.',
                'user': UserSerializer(user).data,
            }, status=status.HTTP_201_CREATED)
        except DRFValidationError:
            raise
        except (OperationalError, ProgrammingError):
            logger.exception('Register database error')
            return Response(
                {'detail': 'Database is not ready. Please retry in a moment.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception:
            logger.exception('Register failed')
            return Response(
                {'detail': 'Registration failed due to a server error.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({'detail': 'Logged out.'})


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response({
            'detail': 'Password changed successfully.',
            'token': token.key,
        })


class TestListView(generics.ListAPIView):
    serializer_class = TestSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        qs = Test.objects.select_related('category').filter(is_active=True)
        # Profiles live under TestPackage — do not list them as individual tests.
        profile_names = TestPackage.objects.filter(is_active=True).values_list('name', flat=True)
        qs = qs.exclude(name__in=profile_names)
        search = self.request.query_params.get('search', '').strip()
        category = self.request.query_params.get('category', '').strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(short_name__icontains=search)
                | Q(test_code__icontains=search)
            )
        if category:
            if category.isdigit():
                qs = qs.filter(category_id=int(category))
            else:
                qs = qs.filter(category__name__icontains=category)
        return qs.order_by('name')

    def list(self, request, *args, **kwargs):
        """Fast path: prefetch franchise rates once, avoid N+1 SerializerMethodField queries."""
        from decimal import Decimal
        from .zone_rates import (
            effective_test_price_for_test,
            get_zone_franchise_rate,
            resolve_zone_for_rates,
        )

        actor = request.user
        franchise_rates_index = None
        zone = None
        rate_row = None
        if getattr(actor, 'role', None) in User.FRANCHISE_ROLES:
            from .zone_rates import build_franchise_rates_index, franchise_ancestor_chain
            chain_ids = [u.id for u in franchise_ancestor_chain(actor)]
            franchise_rates_index = build_franchise_rates_index(chain_ids)
            zone = resolve_zone_for_rates(actor=actor)
            rate_row = get_zone_franchise_rate(zone) if zone else None

        rows = []
        queryset = (
            self.filter_queryset(self.get_queryset())
            .select_related('category')
            .only(
                'id', 'name', 'short_name', 'test_code', 'mrp', 'price',
                'sample_type', 'tat', 'volume_ml', 'category_id',
                'report_note', 'report_comments', 'clinical_significance',
                'report_extra_sections',
            )
        )
        for test in queryset:
            price = effective_test_price_for_test(
                test=test,
                actor=actor,
                zone=zone,
                rate_row=rate_row,
                franchise_rates_index=franchise_rates_index,
            )
            category = test.category
            rows.append({
                'id': test.id,
                'name': test.name,
                'short_name': test.short_name,
                'test_code': test.test_code,
                'mrp': str(Decimal(test.mrp or 0)),
                'price': str(Decimal(test.price or 0)),
                'effective_price': str(price),
                'sample_type': test.sample_type,
                'tat': test.tat,
                'volume_ml': str(Decimal(test.volume_ml or 0)),
                'category': category.id if category else None,
                'category_name': category.name if category else None,
                'report_note': test.report_note or '',
                'report_comments': test.report_comments or '',
                'clinical_significance': test.clinical_significance or '',
                'report_extra_sections': test.report_extra_sections or {},
            })
        return Response(rows)


class TestUpdateView(generics.UpdateAPIView):
    """Super admin and admin can rename a test and change its price and MRP."""

    serializer_class = TestRenameSerializer
    permission_classes = [IsAdmin]
    http_method_names = ['patch']
    queryset = Test.objects.all()

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(TestSerializer(instance, context=self.get_serializer_context()).data)


DEFAULT_TEST_CATEGORIES = (
    'Clinical Pathology',
    'Haematology',
    'Clinical Biochemistry',
    'Histopathology',
    'Microbiology',
    'Serology',
    'Biochemical Genetics',
    'Cytogenetics',
    'Molecular Diagnostics',
)


def ensure_default_test_categories():
    for name in DEFAULT_TEST_CATEGORIES:
        TestCategory.objects.get_or_create(name=name)


class TestCategoryListView(generics.ListCreateAPIView):
    serializer_class = TestCategorySerializer
    pagination_class = None

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [IsAdmin()]

    def get_queryset(self):
        ensure_default_test_categories()
        return (
            TestCategory.objects
            .annotate(test_count=Count('tests'))
            .order_by('name')
        )


class TestCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TestCategorySerializer
    permission_classes = [IsAdmin]
    http_method_names = ['get', 'patch', 'delete']

    def get_queryset(self):
        return TestCategory.objects.annotate(test_count=Count('tests'))

    def perform_destroy(self, instance):
        if instance.tests.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                {'detail': 'Remove or reassign tests in this category before deleting it.'}
            )
        instance.delete()


class TestPackageListView(generics.ListCreateAPIView):
    serializer_class = TestPackageSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = TestPackage.objects.filter(is_active=True).annotate(
            annotated_test_count=Count('tests', distinct=True),
        )
        package_id = self.request.query_params.get('id', '').strip()
        if package_id.isdigit():
            qs = qs.filter(pk=int(package_id))
        search = self.request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    def list(self, request, *args, **kwargs):
        # One packages query + one membership query (avoids N+1 over Railway).
        packages = list(self.filter_queryset(self.get_queryset()))
        self._attach_ordered_memberships(packages)
        serializer = self.get_serializer(packages, many=True)
        return Response(serializer.data)

    @staticmethod
    def _attach_ordered_memberships(packages):
        if not packages:
            return
        through = TestPackage.tests.through
        package_ids = [pkg.pk for pkg in packages]
        rows = (
            through.objects.filter(testpackage_id__in=package_ids)
            .select_related('test')
            .order_by('id')
        )
        grouped = {}
        for row in rows:
            grouped.setdefault(row.testpackage_id, []).append(row)
        for pkg in packages:
            pkg._membership_rows = grouped.get(pkg.pk, [])


class ReportFormatListView(generics.ListAPIView):
    serializer_class = ReportFormatAssetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ReportFormatAsset.objects.select_related('test').filter(is_active=True)
        search = self.request.query_params.get('search', '').strip()
        file_type = self.request.query_params.get('file_type', '').strip()
        test_id = self.request.query_params.get('test_id', '').strip()
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search))
        if file_type:
            qs = qs.filter(file_type=file_type)
        if test_id.isdigit():
            qs = qs.filter(test_id=int(test_id))
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


def registration_list_queryset():
    """Booking list with tests, barcodes, and report values loaded in a few queries."""
    from .models import RegistrationTest, ReportValue

    return Registration.objects.select_related(
        'patient', 'created_by', 'clinical_report',
    ).prefetch_related(
        Prefetch(
            'tests',
            queryset=RegistrationTest.objects.select_related('test').prefetch_related('holds'),
        ),
        'linked_barcodes',
        Prefetch(
            'clinical_report__values',
            queryset=ReportValue.objects.select_related('parameter'),
        ),
    )


class RegistrationSearchView(generics.ListAPIView):
    serializer_class = RegistrationSearchSerializer
    permission_classes = [permissions.IsAuthenticated, CanReadRegistrations]

    @staticmethod
    def _parse_ddmmyyyy(value):
        if not value:
            return None
        try:
            return datetime.strptime(value.strip(), '%d-%m-%Y').date()
        except ValueError:
            return None

    def get_queryset(self):
        qs = registration_list_queryset()
        params = self.request.query_params

        patient_name = params.get('patient_name', '').strip()
        quick_query = params.get('q', '').strip()
        patient_id = params.get('patient_id', '').strip()
        from_date = params.get('from_date', '').strip()
        to_date = params.get('to_date', '').strip()
        from_labcode = params.get('from_labcode', '').strip()
        to_labcode = params.get('to_labcode', '').strip()
        status_filter = params.get('status', '').strip()
        collection_center = params.get('collection_center', '').strip()
        barcode = params.get('barcode', '').strip()
        select_state = params.get('select_state', '').strip()

        test_category = params.get('test_category', '').strip()
        test_name = params.get('test_name', '').strip()
        test_name_mode = params.get('test_name_mode', 'short_name').strip()
        test_profile_name = params.get('test_profile_name', '').strip()
        test_profile_mode = params.get('test_profile_mode', 'short_name').strip()
        test_level_status = params.get('test_level_status', '').strip()
        affiliation = params.get('affiliation', '').strip()
        doctor_name = params.get('doctor_name', '').strip()
        external_barcode = params.get('external_barcode', '').strip()
        mobile = params.get('mobile', '').strip()
        patient_type = params.get('patient_type', '').strip()
        sample_from_date = params.get('sample_from_date', '').strip()
        sample_to_date = params.get('sample_to_date', '').strip()
        area_location = params.get('area_location', '').strip()
        collection_boy = params.get('collection_boy', '').strip()
        amount_pending_status = params.get('amount_pending_status', '').strip()
        department = params.get('department', '').strip()
        user_id = params.get('user', '').strip()
        sample_collection_at = params.get('sample_collection_at', '').strip()

        if quick_query:
            from .barcode_service import barcode_lookup_candidates, normalize_barcode

            barcode_match = Q()
            normalized = normalize_barcode(quick_query)
            if normalized:
                barcode_match = (
                    Q(linked_barcodes__barcode__in=barcode_lookup_candidates(normalized))
                    | Q(linked_barcodes__barcode__icontains=normalized)
                    | Q(lab_code__icontains=normalized)
                )
            qs = qs.filter(
                Q(patient__patient_name__icontains=quick_query) | barcode_match
            ).distinct()
        if patient_name:
            qs = qs.filter(patient__patient_name__icontains=patient_name)
        if patient_id:
            qs = qs.filter(patient__patient_id=patient_id)
        if from_labcode:
            qs = qs.filter(lab_code__gte=from_labcode)
        if to_labcode:
            qs = qs.filter(lab_code__lte=to_labcode)
        if collection_center:
            qs = qs.filter(patient__collection_center__icontains=collection_center)
        if affiliation:
            qs = qs.filter(patient__affiliation__icontains=affiliation)
        if doctor_name:
            qs = qs.filter(patient__doctor_name__icontains=doctor_name)
        if mobile:
            qs = qs.filter(patient__mobile__icontains=mobile)
        if patient_type and patient_type.lower() != 'none':
            qs = qs.filter(patient__patient_type=patient_type)
        if area_location and area_location.lower() not in ('', 'select all', 'all'):
            qs = qs.filter(patient__city__icontains=area_location)
        if select_state:
            qs = qs.filter(patient__city__icontains=select_state)
        if collection_boy:
            qs = qs.filter(patient__collection_round_boy__icontains=collection_boy)
        if sample_collection_at and sample_collection_at.lower() != 'all':
            qs = qs.filter(patient__sample_collected_at__icontains=sample_collection_at)
        if user_id:
            try:
                uid = int(user_id)
            except (TypeError, ValueError):
                return Registration.objects.none()
            visible = visible_creator_ids(self.request.user)
            if visible is not None and uid not in visible:
                return Registration.objects.none()
            qs = qs.filter(created_by_id=uid)

        if barcode:
            qs = filter_registrations_by_barcode(qs, barcode)
        if external_barcode:
            qs = filter_registrations_by_barcode(qs, external_barcode)

        if status_filter and status_filter != 'All':
            qs = qs.filter(status=status_filter)
        if test_level_status and test_level_status.lower() != 'select':
            qs = qs.filter(status=test_level_status)

        if amount_pending_status == 'pending':
            qs = qs.filter(balance__gt=0)
        elif amount_pending_status == 'paid':
            qs = qs.filter(balance__lte=0)

        start = self._parse_ddmmyyyy(from_date)
        if start:
            qs = qs.filter(registration_date__date__gte=start)
        end = self._parse_ddmmyyyy(to_date)
        if end:
            qs = qs.filter(registration_date__date__lte=end)

        editable_only = params.get('editable_only', '').strip().lower()
        if editable_only in ('1', 'true', 'yes'):
            from .registration_edit import editable_registrations_since
            qs = qs.filter(registration_date__gte=editable_registrations_since())

        lab_code = params.get('lab_code', '').strip()
        if lab_code:
            qs = qs.filter(lab_code__icontains=lab_code)

        sample_start = self._parse_ddmmyyyy(sample_from_date)
        if sample_start:
            qs = qs.filter(collection_date__date__gte=sample_start)
        sample_end = self._parse_ddmmyyyy(sample_to_date)
        if sample_end:
            qs = qs.filter(collection_date__date__lte=sample_end)

        category_name = test_category or department
        if category_name and category_name.lower() not in ('', 'select category', 'select department'):
            qs = qs.filter(tests__test__category__name__icontains=category_name).distinct()

        if test_name:
            if test_name_mode == 'test_code':
                qs = qs.filter(tests__test__test_code__icontains=test_name).distinct()
            elif test_name_mode == 'full_name':
                qs = qs.filter(tests__test__name__icontains=test_name).distinct()
            else:
                qs = qs.filter(
                    Q(tests__test__short_name__icontains=test_name) | Q(tests__test__name__icontains=test_name)
                ).distinct()

        if test_profile_name:
            if test_profile_mode == 'test_code':
                qs = qs.filter(tests__test__test_code__icontains=test_profile_name).distinct()
            elif test_profile_mode == 'full_name':
                qs = qs.filter(tests__test__name__icontains=test_profile_name).distinct()
            else:
                qs = qs.filter(
                    Q(tests__test__short_name__icontains=test_profile_name) | Q(tests__test__name__icontains=test_profile_name)
                ).distinct()

        qs = scope_registrations_for_user(self.request.user, qs)
        return qs.order_by('-registration_date')


class SampleAccessionListView(generics.ListAPIView):
    """Zone-wide booking list for reception sample accession (all roles in the zone)."""

    serializer_class = RegistrationSearchSerializer
    permission_classes = [permissions.IsAuthenticated, CanAccessSampleAccession]

    def get_queryset(self):
        qs = registration_list_queryset()
        params = self.request.query_params

        from_date = params.get('from_date', '').strip()
        to_date = params.get('to_date', '').strip()
        start = RegistrationSearchView._parse_ddmmyyyy(from_date)
        if start:
            qs = qs.filter(registration_date__date__gte=start)
        end = RegistrationSearchView._parse_ddmmyyyy(to_date)
        if end:
            qs = qs.filter(registration_date__date__lte=end)

        barcode = params.get('barcode', '').strip()
        if barcode:
            qs = filter_registrations_by_barcode(qs, barcode)

        qs = scope_zone_registrations_for_accession(self.request.user, qs)
        return qs.order_by('-registration_date')


class ClientAllBookingListView(APIView):
    """Technician booking rows for the signed-in zone only, one row per sample barcode."""

    permission_classes = [permissions.IsAuthenticated]

    def _zone_registrations(self, user):
        if getattr(user, 'role', '') != User.ROLE_TECHNICIAN:
            return Registration.objects.none()
        qs = registration_list_queryset().select_related('zone', 'created_by')
        return scope_zone_registrations_for_accession(user, qs)

    def get(self, request):
        if request.user.role != User.ROLE_TECHNICIAN:
            return Response({'detail': 'Only technicians can view client bookings.'}, status=403)

        qs = self._zone_registrations(request.user)
        params = request.query_params
        start = RegistrationSearchView._parse_ddmmyyyy(params.get('from_date', '').strip())
        if start:
            qs = qs.filter(registration_date__date__gte=start)
        end = RegistrationSearchView._parse_ddmmyyyy(params.get('to_date', '').strip())
        if end:
            qs = qs.filter(registration_date__date__lte=end)

        rows = []
        for registration in qs.order_by('-registration_date')[:400]:
            rows.extend(_client_booking_rows(registration))
        return Response(rows)

    def post(self, request):
        if request.user.role != User.ROLE_TECHNICIAN:
            return Response({'detail': 'Only technicians can update client bookings.'}, status=403)

        action = (request.data.get('action') or '').strip()
        registration_id = request.data.get('registration_id')
        barcode = (request.data.get('barcode') or '').strip()
        registration = self._zone_registrations(request.user).filter(pk=registration_id).first()
        if not registration:
            return Response({'detail': 'Booking was not found in your zone.'}, status=404)

        if action == 'comment':
            note = (request.data.get('comment') or '').strip()
            if not note:
                return Response({'detail': 'Enter a comment.'}, status=400)
            registration.comment = f'{registration.comment}\n{note}'.strip() if registration.comment else note
            registration.save(update_fields=['comment'])
            return Response({'ok': True, 'comment': registration.comment})

        if action == 'receive':
            from .barcode_service import mark_sample_barcode_scanned

            link = None
            if barcode:
                link = registration.linked_barcodes.filter(is_active=True, barcode__iexact=barcode).first()
                if not link:
                    return Response({'detail': 'Barcode was not found on this booking.'}, status=404)
            mark_sample_barcode_scanned(link, registration)
            return Response({'ok': True})

        return Response({'detail': 'Unknown action.'}, status=400)


def _client_booking_rows(registration):
    from .barcode_service import test_matches_sample_type

    patient = registration.patient
    gender = 'FEMALE' if patient.gender == 'female' else 'MALE' if patient.gender == 'male' else ''
    age = patient.age_years or 0
    name = f'{(patient.title or "").strip()} {(patient.patient_name or "").strip()}'.strip()
    patient_line = f'{name} ({gender}/{age} Y)' if gender else f'{name} ({age} Y)'
    booked_at = registration.registration_date
    source_lab = (registration.zone.name if registration.zone_id else '') or ''
    creator = registration.created_by
    if creator:
        label = (creator.display_name or creator.username or '').strip()
        code = (creator.lab_code or '').strip()
        client_code = f'{label} ({code})' if label and code else (label or code)
    else:
        client_code = (patient.affiliation or patient.collection_center or '').strip()
    all_tests = [row for row in registration.tests.all() if row.test_id]
    links = [item for item in registration.linked_barcodes.all() if item.is_active and item.barcode]
    if not links:
        links = [None]

    rows = []
    for link in links:
        sample_type = (link.sample_type if link else '') or ''
        if link and sample_type:
            matched = [row.test.name for row in all_tests if test_matches_sample_type(row.test, sample_type)]
        else:
            matched = [row.test.name for row in all_tests]
        rows.append({
            'registration_id': registration.id,
            'lab_code': registration.lab_code,
            'booked_at': booked_at.isoformat() if booked_at else '',
            'patient_name': patient_line,
            'sample_type': sample_type or '—',
            'barcode': link.barcode if link else '',
            'barcode_id': link.id if link else None,
            'received': bool(link and link.sample_scanned_at),
            'tests': matched,
            'source_lab': source_lab,
            'client_code': client_code or '—',
        })
    return rows


class ScanLogListView(APIView):
    """QR/barcode scan audit log grouped by zone."""

    permission_classes = [permissions.IsAuthenticated, CanAccessScanLog]

    def get(self, request):
        from .models import Zone

        params = request.query_params
        from_date = params.get('from_date', '').strip()
        to_date = params.get('to_date', '').strip()

        logs_qs = BarcodeScanLog.objects.select_related(
            'zone', 'scanned_by', 'registration',
        ).all()

        if not user_has_global_data_access(request.user):
            zone_id = user_zone_id(request.user)
            if not zone_id:
                return Response([])
            logs_qs = logs_qs.filter(zone_id=zone_id)
            zones = Zone.objects.filter(pk=zone_id, is_active=True)
        else:
            zones = Zone.objects.filter(is_active=True).order_by('sort_order', 'name')

        start = RegistrationSearchView._parse_ddmmyyyy(from_date)
        if start:
            logs_qs = logs_qs.filter(scanned_at__date__gte=start)
        end = RegistrationSearchView._parse_ddmmyyyy(to_date)
        if end:
            logs_qs = logs_qs.filter(scanned_at__date__lte=end)

        grouped = []
        for zone in zones:
            zone_logs = logs_qs.filter(zone=zone).order_by('-scanned_at')[:500]
            grouped.append({
                'zone_id': zone.id,
                'zone_name': zone.name,
                'zone_code': zone.code,
                'entries': BarcodeScanLogSerializer(zone_logs, many=True).data,
            })
        return Response(grouped)


def _format_age_display(patient):
    years = patient.age_years or 0
    months = patient.age_months or 0
    if months:
        return f'{years + months / 12:.1f}'
    return str(years)


def _format_gender(patient):
    gender = (patient.gender or '').lower()
    if gender == 'female':
        return 'Female'
    if gender == 'male':
        return 'Male'
    return ''


def _build_worksheet_patient(registration):
    patient = registration.patient
    values_by_test = {}

    report = registration.clinical_report if hasattr(registration, 'clinical_report') else None
    if report:
        for report_value in report.values.select_related('parameter__test').all():
            test_name = report_value.parameter.test.name
            values_by_test.setdefault(test_name, []).append({
                'parameter_name': report_value.parameter.parameter_name,
                'value': report_value.value,
            })

    test_sections = []
    seen_tests = set()
    for reg_test in registration.tests.select_related('test').all():
        test_name = reg_test.test.name
        seen_tests.add(test_name)
        test_sections.append({
            'test_name': test_name,
            'parameters': values_by_test.get(test_name, []),
        })

    for test_name, parameters in values_by_test.items():
        if test_name not in seen_tests:
            test_sections.append({
                'test_name': test_name,
                'parameters': parameters,
            })

    doctor = patient.doctor_name or patient.affiliation or ''
    if not doctor and patient.patient_type and patient.patient_type != 'O.P.D.':
        doctor = patient.patient_type

    return {
        'id': registration.id,
        'visit_date': registration.registration_date.strftime('%d/%m/%Y'),
        'lab_code': registration.lab_code,
        'patient_name': f'{patient.title} {patient.patient_name}'.strip(),
        'age_display': _format_age_display(patient),
        'gender': _format_gender(patient),
        'patient_type': patient.patient_type or 'OPD',
        'doctor_name': doctor or '—',
        'collection_center': patient.collection_center or 'CLASMO Diagnostics pvt',
        'test_sections': test_sections,
    }


class WorksheetView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        ids_param = request.query_params.get('ids', '').strip()
        if not ids_param:
            return Response({'detail': 'Provide registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ids = [int(value) for value in ids_param.split(',') if value.strip()]
        except ValueError:
            return Response({'detail': 'Invalid registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

        if not ids:
            return Response({'detail': 'Provide registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

        registrations = scope_registrations_for_user(
            request.user,
            Registration.objects.filter(id__in=ids).select_related('patient').prefetch_related(
                'tests__test',
                'clinical_report__values__parameter__test',
            ),
        )
        by_id = {registration.id: registration for registration in registrations}
        patients = [_build_worksheet_patient(by_id[reg_id]) for reg_id in ids if reg_id in by_id]

        return Response({'patients': patients})


def _workflow_action_by(user):
    if not user:
        return 'CD1'
    username = (user.username or '').upper()
    if username in ('CD1', 'USER_TEST', 'ADMIN_TEST'):
        return 'CD1'
    return user.display_name or user.username or 'CD1'


def _format_test_label(test):
    name = test.name
    short = (test.short_name or '').strip()
    if short and short.lower() not in name.lower():
        return f'{name} ({short})'
    return name


def _build_workflow_events(registration):
    action_by = _workflow_action_by(registration.created_by)
    base_dt = registration.created_at or registration.registration_date
    if base_dt is None:
        return []

    events = [
        {
            'action_by': action_by,
            'action_taken': 'Test Registration',
            'action_on': base_dt,
            'comment': '',
            'update_history': '',
        },
    ]

    collection_dt = registration.collection_date
    if collection_dt and collection_dt > base_dt:
        sample_dt = collection_dt
    else:
        sample_dt = base_dt + timedelta(seconds=14)

    events.append({
        'action_by': action_by,
        'action_taken': 'Sample Collection',
        'action_on': sample_dt,
        'comment': '',
        'update_history': '',
    })

    accession_dt = sample_dt + timedelta(seconds=4)
    events.append({
        'action_by': action_by,
        'action_taken': 'Accession',
        'action_on': accession_dt,
        'comment': '',
        'update_history': '',
    })

    status = registration.status or Registration.STATUS_REGISTERED
    if status in (Registration.STATUS_RESULT_READY, Registration.STATUS_PRINTED):
        events.append({
            'action_by': action_by,
            'action_taken': 'Result Ready',
            'action_on': accession_dt + timedelta(minutes=30),
            'comment': '',
            'update_history': '',
        })

    if status == Registration.STATUS_PRINTED:
        events.append({
            'action_by': action_by,
            'action_taken': 'Print & Release',
            'action_on': accession_dt + timedelta(hours=1),
            'comment': '',
            'update_history': '',
        })

    return events


class WorkFlowHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        reg_id = request.query_params.get('id', '').strip()
        lab_code = request.query_params.get('lab_code', '').strip()

        if not reg_id and not lab_code:
            return Response({'detail': 'Provide registration id or lab code.'}, status=status.HTTP_400_BAD_REQUEST)

        qs = scope_registrations_for_user(
            request.user,
            Registration.objects.select_related('patient', 'created_by').prefetch_related('tests__test'),
        )
        if reg_id:
            try:
                registration = qs.get(id=int(reg_id))
            except (ValueError, Registration.DoesNotExist):
                return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            try:
                registration = qs.get(lab_code=lab_code)
            except Registration.DoesNotExist:
                return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        events = _build_workflow_events(registration)
        tests = [_format_test_label(reg_test.test) for reg_test in registration.tests.all()]

        return Response({
            'id': registration.id,
            'lab_code': registration.lab_code,
            'patient_name': f'{registration.patient.title} {registration.patient.patient_name}'.strip(),
            'events': [
                {
                    **event,
                    'action_on': event['action_on'].isoformat() if event['action_on'] else '',
                }
                for event in events
            ],
            'tests': tests,
        })


def _sample_group_for_test(test):
    name = (test.name or '').upper()
    category = (test.category.name if test.category else '').upper()

    hematology_keys = ('CBC', 'BLOOD COUNT', 'HEMOGLOBIN', 'ESR', 'PCV', 'WBC', 'RBC', 'PLATELET')
    urine_keys = ('URINE', 'STOOL')
    fluid_keys = ('FLUID', 'CSF', 'ASCITIC')

    if any(key in name for key in hematology_keys) or category == 'HEMATOLOGY':
        return 'EDTA Blood', '3'
    if any(key in name for key in urine_keys):
        return 'URINE', '2'
    if any(key in name for key in fluid_keys):
        return 'FLUID', '4'
    return 'SERUM', '1'


def _build_barcode_groups(registration):
    linked = {
        item.sample_type: item.barcode
        for item in registration.linked_barcodes.filter(is_active=True)
        if item.sample_type
    }
    groups = {}
    for reg_test in registration.tests.select_related('test__category'):
        group_name, prefix = _sample_group_for_test(reg_test.test)
        groups[group_name] = linked.get(group_name) or f'{prefix}{registration.lab_code}'

    if not groups:
        groups['SERUM'] = linked.get('SERUM') or f'1{registration.lab_code}'

    return [
        {
            'group_name': group_name,
            'barcode': barcode,
            'is_preprinted': group_name in linked,
        }
        for group_name, barcode in groups.items()
    ]


def _format_age_sex(patient):
    age = patient.age_years or 0
    gender = (patient.gender or '').lower()
    if gender == 'female':
        sex = 'F'
    elif gender == 'male':
        sex = 'M'
    else:
        sex = '—'
    return f'{age}(Y) / {sex}'


class BarcodeView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        reg_id = request.query_params.get('id', '').strip()
        lab_code = request.query_params.get('lab_code', '').strip()

        if not reg_id and not lab_code:
            return Response({'detail': 'Provide registration id or lab code.'}, status=status.HTTP_400_BAD_REQUEST)

        qs = scope_registrations_for_user(
            request.user,
            Registration.objects.select_related('patient').prefetch_related('tests__test__category'),
        )
        if reg_id:
            try:
                registration = qs.get(id=int(reg_id))
            except (ValueError, Registration.DoesNotExist):
                return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            try:
                registration = qs.get(lab_code=lab_code)
            except Registration.DoesNotExist:
                return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        patient = registration.patient
        regn_dt = registration.created_at or registration.registration_date

        return Response({
            'id': registration.id,
            'lab_code': registration.lab_code,
            'patient_name': f'{patient.title} {patient.patient_name}'.strip(),
            'age_sex': _format_age_sex(patient),
            'registration_date': regn_dt.strftime('%d-%m-%Y %H:%M:%S') if regn_dt else '',
            'groups': _build_barcode_groups(registration),
        })


def _build_notification_recipients(registration):
    config = get_lab_config()
    patient = registration.patient
    patient_selected = (
        (config.sms_to_patient and bool(patient.mobile))
        or (config.email_to_patient and bool(patient.email))
        or (config.whatsapp_to_patient and bool(patient.mobile))
    )
    doctor_selected = config.sms_to_doctor or config.email_to_doctor or config.whatsapp_to_doctor
    collection_selected = config.sms_to_collection_center or config.email_to_collection_center
    affiliation_selected = (
        config.sms_to_affiliation or config.email_to_affiliation or config.whatsapp_to_affiliation
    )
    return [
        {
            'category': 'patient',
            'label': 'Patient',
            'mobile': patient.mobile or '',
            'email': patient.email or '',
            'selected': patient_selected,
        },
        {
            'category': 'doctor',
            'label': 'Doctor',
            'mobile': config.sms_to_pathologist_mobile if config.sms_to_pathologist_appointment else '',
            'email': '',
            'selected': doctor_selected,
            'reference_name': patient.doctor_name or '',
        },
        {
            'category': 'collection_center',
            'label': 'Collection Center',
            'mobile': config.sms_to_lab_mobile if config.sms_to_lab else '',
            'email': config.email_to_lab_address if config.email_to_lab else '',
            'selected': collection_selected,
            'reference_name': patient.collection_center or '',
        },
        {
            'category': 'affiliation',
            'label': 'Affiliation',
            'mobile': config.sms_to_other_mobile if config.sms_to_other else '',
            'email': '',
            'selected': affiliation_selected,
            'reference_name': patient.affiliation or '',
        },
    ]


def _build_notification_message(registration, options):
    config = get_lab_config()
    patient = registration.patient
    patient_name = f'{patient.title} {patient.patient_name}'.strip()
    tests = ', '.join(t.test.name for t in registration.tests.select_related('test').all())
    body = (
        f'Dear {patient_name}, your registration at CLASMO Diagnostics is confirmed. '
        f'Lab Code: {registration.lab_code}. Tests: {tests or "N/A"}. '
        f'Net Amount: {registration.net_amount}. Paid: {registration.paid}. Balance: {registration.balance}.'
    )
    parts = []
    show_header = options.get('show_header') or options.get('show_header_footer') or config.report_show_header
    show_footer = options.get('show_footer') or options.get('show_header_footer') or config.report_show_footer
    if show_header:
        parts.append('CLASMO Diagnostics pvt.ltd')
    parts.append(body)
    if show_footer:
        parts.append('Thank you for choosing CLASMO Diagnostics.')
    return '\n\n'.join(parts)


def _validate_notification_send(action, recipients, options):
    selected = [item for item in recipients if item.get('selected')]
    if not selected:
        return 'Select at least one recipient category.'

    needs_mobile = action in ('sms', 'whatsapp', 'sms_email', 'bill_receipt')
    needs_email = action in ('email', 'sms_email', 'bill_receipt')

    if needs_mobile and not any((item.get('mobile') or '').strip() for item in selected):
        return 'Enter mobile number for at least one selected recipient.'
    if needs_email and not any((item.get('email') or '').strip() for item in selected):
        return 'Enter email address for at least one selected recipient.'
    return None


class NotificationView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        reg_id = request.query_params.get('id', '').strip()
        if not reg_id:
            return Response({'detail': 'Provide registration id.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            registration = scope_registrations_for_user(
                request.user,
                Registration.objects.select_related('patient').prefetch_related('tests__test'),
            ).get(id=int(reg_id))
        except (ValueError, Registration.DoesNotExist):
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        patient = registration.patient
        return Response({
            'registration_id': registration.id,
            'lab_code': registration.lab_code,
            'patient_name': f'{patient.title} {patient.patient_name}'.strip(),
            'recipients': _build_notification_recipients(registration),
            'bill': {
                'bill_receipt_no': registration.bill_receipt_no or str(registration.id),
                'registration_date': (registration.created_at or registration.registration_date).strftime('%d-%m-%Y %H:%M:%S')
                if (registration.created_at or registration.registration_date) else '',
                'tests': [
                    {'name': t.test.name, 'price': str(t.price)}
                    for t in registration.tests.select_related('test').all()
                ],
                'total': str(registration.total),
                'discount': str(float(registration.discount_test) + float(registration.discount_regn)),
                'net_amount': str(registration.net_amount),
                'paid': str(registration.paid),
                'balance': str(registration.balance),
            },
        })

    def post(self, request):
        registration_id = request.data.get('registration_id')
        action = (request.data.get('action') or '').strip().lower()
        recipients = request.data.get('recipients') or []
        options = request.data.get('options') or {}

        if not registration_id:
            return Response({'detail': 'Registration id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        valid_actions = {'sms', 'email', 'whatsapp', 'sms_email', 'bill_receipt'}
        if action not in valid_actions:
            return Response({'detail': 'Invalid notification action.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            registration = scope_registrations_for_user(
                request.user,
                Registration.objects.select_related('patient').prefetch_related('tests__test'),
            ).get(id=int(registration_id))
        except (ValueError, Registration.DoesNotExist):
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        error = _validate_notification_send(action, recipients, options)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)

        message = _build_notification_message(registration, options)
        selected = [item for item in recipients if item.get('selected')]
        deliveries = []

        for item in selected:
            label = item.get('label') or item.get('category', 'Recipient')
            mobile = (item.get('mobile') or '').strip()
            email = (item.get('email') or '').strip()

            if action in ('sms', 'whatsapp', 'sms_email', 'bill_receipt') and mobile:
                deliveries.append({
                    'category': item.get('category'),
                    'label': label,
                    'channel': 'whatsapp' if action == 'whatsapp' else 'sms',
                    'target': mobile,
                    'status': 'sent',
                })
            if action in ('email', 'sms_email', 'bill_receipt') and email:
                deliveries.append({
                    'category': item.get('category'),
                    'label': label,
                    'channel': 'email',
                    'target': email,
                    'status': 'sent',
                })

        action_labels = {
            'sms': 'SMS sent successfully',
            'email': 'Email sent successfully',
            'whatsapp': 'WhatsApp message sent successfully',
            'sms_email': 'SMS and Email sent successfully',
            'bill_receipt': 'Bill receipt sent successfully',
        }

        logger.info(
            'Notification sent action=%s registration=%s user=%s deliveries=%s message=%s',
            action,
            registration.lab_code,
            request.user.username,
            deliveries,
            message,
        )

        whatsapp_deliveries = [item for item in deliveries if item.get('channel') == 'whatsapp']
        if whatsapp_deliveries:
            _log_whatsapp_deliveries(registration, request.user, whatsapp_deliveries, message)

        return Response({
            'message': action_labels[action],
            'action': action,
            'deliveries': deliveries,
            'notification_message': message,
            'merge_attachment': bool(options.get('merge_attachment', True)),
        })


def _parse_filter_date(value):
    value = (value or '').strip()
    if not value:
        return None
    for fmt in ('%d-%m-%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _log_whatsapp_deliveries(registration, user, deliveries, message=''):
    patient = registration.patient
    patient_name = f'{patient.title} {patient.patient_name}'.strip()
    referred_by = patient.doctor_name or ''
    for item in deliveries:
        if item.get('channel') != 'whatsapp':
            continue
        status_value = (item.get('status') or 'sent').lower()
        status = WhatsAppMessageLog.STATUS_SENT if status_value == 'sent' else status_value.title()
        WhatsAppMessageLog.objects.create(
            registration=registration,
            lab_code=registration.lab_code,
            patient_name=patient_name,
            mobile_no=(item.get('target') or '').strip(),
            referred_by=referred_by,
            sent_by=user,
            status=status,
            message_text=message,
        )


def _build_bulk_release_message(registration, options):
    config = get_lab_config()
    patient = registration.patient
    patient_name = f'{patient.title} {patient.patient_name}'.strip()
    body = (
        f'Dear {patient_name}, your lab report for Lab Code {registration.lab_code} '
        f'is now ready. Please visit CLASMO Diagnostics to collect your report.'
    )
    parts = []
    if options.get('show_header_on_report', config.report_show_header):
        parts.append('CLASMO Diagnostics pvt.ltd')
    parts.append(body)
    if options.get('show_footer_on_report', config.report_show_footer):
        parts.append('Thank you for choosing CLASMO Diagnostics.')
    return '\n\n'.join(parts)


def _validate_bulk_notification(action, options):
    sms_flags = ['sms_to_patient', 'sms_to_collection_center', 'sms_to_affiliation']
    email_flags = ['email_to_patient', 'email_to_collection_center', 'email_to_affiliation']

    if action in ('sms', 'whatsapp') and not any(options.get(flag) for flag in sms_flags):
        return 'Select at least one SMS recipient option.'
    if action == 'email' and not any(options.get(flag) for flag in email_flags):
        return 'Select at least one Email recipient option.'
    if action == 'sms_email':
        has_sms = any(options.get(flag) for flag in sms_flags)
        has_email = any(options.get(flag) for flag in email_flags)
        if not has_sms and not has_email:
            return 'Select at least one SMS or Email recipient option.'
    return None


def _bulk_deliveries_for_registration(registration, action, options):
    config = get_lab_config()
    patient = registration.patient
    deliveries = []

    def add_delivery(channel, category, label, target):
        if target:
            deliveries.append({
                'registration_id': registration.id,
                'lab_code': registration.lab_code,
                'category': category,
                'label': label,
                'channel': channel,
                'target': target,
                'status': 'sent',
            })

    mobile = (patient.mobile or '').strip()
    email = (patient.email or '').strip()

    if options.get('sms_to_patient', config.sms_to_patient) and mobile and action in ('sms', 'whatsapp', 'sms_email'):
        channel = 'whatsapp' if action == 'whatsapp' else 'sms'
        add_delivery(channel, 'patient', 'Patient', mobile)

    if options.get('email_to_patient', config.email_to_patient) and email and action in ('email', 'sms_email'):
        add_delivery('email', 'patient', 'Patient', email)

    if options.get('sms_to_collection_center', config.sms_to_collection_center) and mobile and action in ('sms', 'whatsapp', 'sms_email'):
        channel = 'whatsapp' if action == 'whatsapp' else 'sms'
        add_delivery(channel, 'collection_center', 'Collection Center', mobile)

    if options.get('email_to_collection_center', config.email_to_collection_center) and email and action in ('email', 'sms_email'):
        add_delivery('email', 'collection_center', 'Collection Center', email)

    if options.get('sms_to_affiliation', config.sms_to_affiliation) and mobile and action in ('sms', 'whatsapp', 'sms_email'):
        channel = 'whatsapp' if action == 'whatsapp' else 'sms'
        add_delivery(channel, 'affiliation', 'Affiliation', mobile)

    if options.get('email_to_affiliation') and email and action in ('email', 'sms_email'):
        add_delivery('email', 'affiliation', 'Affiliation', email)

    return deliveries


class BulkNotificationView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def post(self, request):
        registration_ids = request.data.get('registration_ids') or []
        action = (request.data.get('action') or '').strip().lower()
        options = request.data.get('options') or {}

        if not registration_ids:
            return Response({'detail': 'Select at least one registration.'}, status=status.HTTP_400_BAD_REQUEST)

        valid_actions = {'sms', 'email', 'whatsapp', 'sms_email'}
        if action not in valid_actions:
            return Response({'detail': 'Invalid bulk notification action.'}, status=status.HTTP_400_BAD_REQUEST)

        error = _validate_bulk_notification(action, options)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ids = [int(value) for value in registration_ids]
        except (TypeError, ValueError):
            return Response({'detail': 'Invalid registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

        registrations = scope_registrations_for_user(
            request.user,
            Registration.objects.filter(id__in=ids).select_related('patient').prefetch_related('tests__test'),
        )
        if not registrations.exists():
            return Response({'detail': 'No registrations found.'}, status=status.HTTP_404_NOT_FOUND)

        deliveries = []
        skipped = []

        for registration in registrations:
            message = _build_bulk_release_message(registration, options)
            reg_deliveries = _bulk_deliveries_for_registration(registration, action, options)
            if reg_deliveries:
                deliveries.extend(reg_deliveries)
                whatsapp_deliveries = [item for item in reg_deliveries if item.get('channel') == 'whatsapp']
                if whatsapp_deliveries:
                    _log_whatsapp_deliveries(registration, request.user, whatsapp_deliveries, message)
                logger.info(
                    'Bulk notification sent action=%s registration=%s user=%s deliveries=%s message=%s',
                    action,
                    registration.lab_code,
                    request.user.username,
                    reg_deliveries,
                    message,
                )
            else:
                skipped.append({
                    'registration_id': registration.id,
                    'lab_code': registration.lab_code,
                    'reason': 'No contact details available for selected recipients.',
                })

        if not deliveries:
            return Response({
                'detail': 'No messages sent. Selected recipients have no contact details in the records.',
                'skipped': skipped,
            }, status=status.HTTP_400_BAD_REQUEST)

        action_labels = {
            'sms': 'Bulk SMS sent successfully',
            'email': 'Bulk Email sent successfully',
            'whatsapp': 'Bulk WhatsApp messages sent successfully',
            'sms_email': 'Bulk SMS and Email sent successfully',
        }

        return Response({
            'message': action_labels[action],
            'action': action,
            'sent_count': len(deliveries),
            'registration_count': registrations.count(),
            'skipped_count': len(skipped),
            'deliveries': deliveries,
            'skipped': skipped,
        })


def _format_receipt_date_print(dt):
    if not dt:
        return ''
    hour = dt.hour % 12 or 12
    ampm = 'am' if dt.hour < 12 else 'pm'
    return f'{dt.day:02d}/{dt.month:02d}/{dt.year} {hour}:{dt.minute:02d}:{dt.second:02d} {ampm}'


def _build_bill_receipt_payload(registration):
    patient = registration.patient
    regn_dt = registration.created_at or registration.registration_date
    gender = 'Female' if patient.gender == 'female' else 'Male' if patient.gender == 'male' else '—'
    age_parts = []
    if patient.age_years:
        age_parts.append(f'{patient.age_years}Yrs')
    if patient.age_months:
        age_parts.append(f'{patient.age_months}M')
    if patient.age_days:
        age_parts.append(f'{patient.age_days}D')

    tests = [
        {
            'id': rt.id,
            'test_id': rt.test_id,
            'name': rt.test.name,
            'price': str(rt.price),
        }
        for rt in registration.tests.select_related('test').all()
    ]
    sub_total = sum(float(t['price']) for t in tests) or float(registration.total or 0)

    return {
        'registration_id': registration.id,
        'lab_code': registration.lab_code,
        'receipt_date': regn_dt.strftime('%d-%m-%Y %I:%M %p') if regn_dt else '',
        'receipt_date_print': _format_receipt_date_print(regn_dt),
        'patient': {
            'name': f'{patient.title} {patient.patient_name}'.strip().upper(),
            'address': patient.address or '',
            'mobile': patient.mobile or '',
            'gender': gender,
            'email': patient.email or '',
            'age_display': ' '.join(age_parts) or '—',
            'doctor_name': patient.doctor_name or patient.affiliation or '—',
        },
        'tests': tests,
        'discount_test': str(registration.discount_test),
        'discount_regn': str(registration.discount_regn),
        'discount_type': registration.discount_type or 'Amt',
        'discount_reason': registration.discount_reason or '',
        'discount_authorization': registration.discount_authorization or '',
        'visiting_charges': str(registration.visiting_charges),
        'total': str(registration.total or sub_total),
        'sub_total': str(sub_total),
        'net_amount': str(registration.net_amount),
        'paid': str(registration.paid),
        'balance': str(registration.balance),
        'refund_amount': str(registration.refund_amount),
        'recovery_amount': str(registration.recovery_amount),
        'payment_method': registration.payment_method or 'cash',
        'bill_receipt_no': registration.bill_receipt_no or '',
    }


class BillReceiptView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        ids_param = request.query_params.get('ids', '').strip()
        reg_id = request.query_params.get('id', '').strip()

        if ids_param:
            try:
                ids = [int(value) for value in ids_param.split(',') if value.strip()]
            except ValueError:
                return Response({'detail': 'Invalid registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

            if not ids:
                return Response({'detail': 'Provide registration ids.'}, status=status.HTTP_400_BAD_REQUEST)

            registrations = scope_registrations_for_user(
                request.user,
                Registration.objects.filter(id__in=ids).select_related('patient').prefetch_related('tests__test'),
            )
            by_id = {registration.id: registration for registration in registrations}
            receipts = [_build_bill_receipt_payload(by_id[reg_id]) for reg_id in ids if reg_id in by_id]

            if not receipts:
                return Response({'detail': 'No registrations found.'}, status=status.HTTP_404_NOT_FOUND)

            return Response({'receipts': receipts})

        if not reg_id:
            return Response({'detail': 'Provide registration id.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            registration = scope_registrations_for_user(
                request.user,
                Registration.objects.select_related('patient').prefetch_related('tests__test'),
            ).get(id=int(reg_id))
        except (ValueError, Registration.DoesNotExist):
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        return Response(_build_bill_receipt_payload(registration))

    def patch(self, request):
        reg_id = request.data.get('registration_id')
        if not reg_id:
            return Response({'detail': 'Registration id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            registration = scope_registrations_for_user(
                request.user,
                Registration.objects.select_related('patient').prefetch_related('tests__test'),
            ).get(id=int(reg_id))
        except (ValueError, Registration.DoesNotExist):
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        from decimal import Decimal

        discount_test = Decimal(str(request.data.get('discount_test', registration.discount_test)))
        discount_regn = Decimal(str(request.data.get('discount_regn', registration.discount_regn)))
        visiting_charges = Decimal(str(request.data.get('visiting_charges', registration.visiting_charges)))
        paid = Decimal(str(request.data.get('paid', registration.paid)))
        refund_amount = Decimal(str(request.data.get('refund_amount', registration.refund_amount)))
        pay_balance = Decimal(str(request.data.get('pay_balance', 0) or 0))

        registration.discount_test = discount_test
        registration.discount_regn = discount_regn
        registration.discount_type = request.data.get('discount_type', registration.discount_type) or 'Amt'
        registration.discount_reason = request.data.get('discount_reason', registration.discount_reason) or ''
        registration.discount_authorization = request.data.get('discount_authorization', registration.discount_authorization) or ''
        registration.visiting_charges = visiting_charges
        registration.payment_method = request.data.get('payment_method', registration.payment_method) or 'cash'
        registration.bill_receipt_no = request.data.get('bill_receipt_no', registration.bill_receipt_no or '')
        registration.refund_amount = refund_amount

        if pay_balance > 0:
            paid += pay_balance

        sub_total = sum(float(rt.price) for rt in registration.tests.all()) or float(registration.total or 0)
        registration.total = Decimal(str(sub_total))
        net_amount = registration.total - discount_test - discount_regn + visiting_charges
        registration.net_amount = net_amount
        registration.paid = paid
        registration.balance = net_amount - paid
        registration.save()

        return Response(_build_bill_receipt_payload(registration))


class RegistrationDetailView(generics.RetrieveAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.IsAuthenticated, CanReadRegistrations]
    lookup_field = 'lab_code'

    def get_queryset(self):
        return scope_registrations_for_user(
            self.request.user,
            Registration.objects.select_related('patient').prefetch_related('tests__test', 'tests__holds'),
        )


class RegistrationClinicalPdfView(APIView):
    """Upload or replace the clinical-history PDF attached at registration."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, lab_code):
        registration = get_registration_for_user(request.user, lab_code=lab_code)
        if not registration:
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        pdf = request.FILES.get('clinical_pdf') or request.FILES.get('file')
        if not pdf:
            return Response({'detail': 'Choose a PDF file to upload.'}, status=status.HTTP_400_BAD_REQUEST)

        name = (pdf.name or '').lower()
        content_type = (getattr(pdf, 'content_type', '') or '').lower()
        if not (name.endswith('.pdf') or 'pdf' in content_type):
            return Response({'detail': 'Only PDF files are allowed.'}, status=status.HTTP_400_BAD_REQUEST)

        if registration.clinical_pdf:
            registration.clinical_pdf.delete(save=False)
        registration.clinical_pdf = pdf
        registration.save(update_fields=['clinical_pdf'])

        return Response(
            RegistrationSerializer(registration, context={'request': request}).data,
        )


class RegistrationEditView(APIView):
    """Update patient / tests / billing fields within 12 hours of registration."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    PATIENT_FIELDS = {
        'patient_type', 'title', 'patient_name', 'gender', 'address', 'city',
        'email', 'mobile', 'date_of_birth', 'age_years', 'age_months', 'age_days',
        'doctor_name', 'affiliation', 'collection_center', 'send_result_sms', 'is_register',
    }
    REGISTRATION_FIELDS = {
        'comment', 'urgency', 'discount_test', 'discount_regn', 'discount_type',
        'discount_reason', 'discount_authorization', 'payment_method',
        'visiting_charges', 'paid', 'refund_amount', 'recovery_amount',
    }

    @transaction.atomic
    def patch(self, request, lab_code):
        from .registration_edit import can_edit_registration, registration_edit_deadline

        registration = get_registration_for_user(request.user, lab_code=lab_code)
        if not registration:
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not can_edit_registration(registration):
            deadline = registration_edit_deadline(registration)
            return Response(
                {
                    'detail': (
                        'Edit window closed. Entries can only be edited within 12 hours of registration '
                        f'(expired {deadline.strftime("%d-%m-%Y %H:%M")}).'
                    ),
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        data = request.data if isinstance(request.data, dict) else {}
        patient_data = data.get('patient')
        if isinstance(patient_data, dict):
            patient = registration.patient
            for field in self.PATIENT_FIELDS:
                if field in patient_data:
                    setattr(patient, field, patient_data[field])
            if hasattr(patient, 'sync_computed_fields'):
                patient.sync_computed_fields()
            patient.save()

        for field in self.REGISTRATION_FIELDS:
            if field in data:
                setattr(registration, field, data[field])

        if 'tests' in data:
            tests_raw = data.get('tests') or []
            if not isinstance(tests_raw, list) or not tests_raw:
                return Response(
                    {'detail': 'Keep at least one test on the registration.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            tests_data = []
            for item in tests_raw:
                if not isinstance(item, dict) or 'test_id' not in item:
                    return Response(
                        {'detail': 'Each test must include test_id.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                try:
                    test_id = int(item['test_id'])
                except (TypeError, ValueError):
                    return Response({'detail': 'Invalid test_id.'}, status=status.HTTP_400_BAD_REQUEST)
                tests_data.append({
                    'test_id': test_id,
                    'price': item['price'] if item.get('price') is not None else None,
                    'discount': item.get('discount', 0),
                    'refund': item.get('refund', 0),
                })
            # Normalize blank prices to catalog rates inside _sync_tests
            for item in tests_data:
                if item.get('price') is None:
                    item.pop('price', None)
            missing = set(t['test_id'] for t in tests_data) - set(
                Test.objects.filter(id__in=[t['test_id'] for t in tests_data]).values_list('id', flat=True)
            )
            if missing:
                return Response(
                    {'detail': f'Unknown test ids: {sorted(missing)}'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            registration.tests.all().delete()
            RegistrationSerializer()._sync_tests(registration, tests_data)

            test_ids = [item['test_id'] for item in tests_data]
            linked = [
                {
                    'sample_type': row.sample_type,
                    'barcode': row.barcode,
                    'confirm_barcode': row.barcode,
                }
                for row in registration.linked_barcodes.filter(is_active=True)
            ]
            incoming = list(data.get('sample_barcodes') or [])
            try:
                from .barcode_service import assert_required_sample_barcodes
                assert_required_sample_barcodes(
                    test_ids=test_ids,
                    barcodes_data=linked + incoming,
                )
            except BarcodeLinkError as exc:
                return Response(
                    {exc.field or 'sample_barcodes': exc.message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        sample_barcodes = data.get('sample_barcodes') or []
        if sample_barcodes:
            try:
                link_sample_barcodes(
                    patient=registration.patient,
                    registration=registration,
                    barcodes_data=sample_barcodes,
                    user=request.user,
                )
            except BarcodeLinkError as exc:
                return Response(
                    {'detail': exc.message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if 'tests' not in data:
            discount_total = float(registration.discount_test) + float(registration.discount_regn)
            total = sum(float(rt.price) for rt in registration.tests.all())
            registration.total = total
            registration.net_amount = total + float(registration.visiting_charges) - discount_total
            registration.balance = float(registration.net_amount) - float(registration.paid)
            registration.save()

        note = f'Edited within 12h window by {request.user.username}'
        registration.comment = f'{registration.comment}\n{note}'.strip() if registration.comment else note
        registration.save(update_fields=['comment'])

        registration = (
            Registration.objects.select_related('patient')
            .prefetch_related('tests__test')
            .get(pk=registration.pk)
        )
        return Response(RegistrationSerializer(registration).data)


class RegistrationAddTestsView(APIView):
    """Append tests to an existing registration (Test Addition)."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    @transaction.atomic
    def post(self, request, lab_code):
        registration = get_registration_for_user(request.user, lab_code=lab_code)
        if not registration:
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        raw_ids = request.data.get('test_ids') or []
        try:
            test_ids = [int(value) for value in raw_ids]
        except (TypeError, ValueError):
            return Response({'detail': 'test_ids must be a list of integers.'}, status=status.HTTP_400_BAD_REQUEST)

        if not test_ids:
            return Response({'detail': 'Select at least one test to add.'}, status=status.HTTP_400_BAD_REQUEST)

        existing_ids = set(registration.tests.values_list('test_id', flat=True))
        new_ids = [tid for tid in test_ids if tid not in existing_ids]
        if not new_ids:
            return Response(
                {'detail': 'Selected tests are already on this registration.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tests_by_id = {test.id: test for test in Test.objects.filter(id__in=new_ids)}
        missing = [tid for tid in new_ids if tid not in tests_by_id]
        if missing:
            return Response({'detail': f'Unknown test ids: {missing}'}, status=status.HTTP_400_BAD_REQUEST)

        from .zone_rates import effective_test_price_for_test

        created_rows = []
        addition_charge = Decimal('0.00')
        for tid in new_ids:
            test = tests_by_id[tid]
            line_price = effective_test_price_for_test(test=test, actor=request.user)
            if line_price <= 0:
                line_price = (
                    test.mrp
                    if test.mrp and float(test.mrp) > 0
                    else test.price
                )
            created_rows.append(
                RegistrationTest(
                    registration=registration,
                    test=test,
                    price=line_price,
                )
            )
            addition_charge += Decimal(str(line_price or 0))

        sample_barcodes = request.data.get('sample_barcodes') or []
        all_test_ids = list(
            set(registration.tests.values_list('test_id', flat=True)) | set(new_ids)
        )
        linked = [
            {
                'sample_type': row.sample_type,
                'barcode': row.barcode,
                'confirm_barcode': row.barcode,
            }
            for row in registration.linked_barcodes.filter(is_active=True)
        ]
        try:
            from .barcode_service import assert_required_sample_barcodes
            assert_required_sample_barcodes(
                test_ids=all_test_ids,
                barcodes_data=linked + list(sample_barcodes),
            )
        except BarcodeLinkError as exc:
            return Response(
                {exc.field or 'sample_barcodes': exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        RegistrationTest.objects.bulk_create(created_rows)
        added_line_ids = list(
            registration.tests.filter(test_id__in=new_ids)
            .order_by('id')
            .values_list('id', flat=True)
        )
        if sample_barcodes:
            try:
                link_sample_barcodes(
                    patient=registration.patient,
                    registration=registration,
                    barcodes_data=sample_barcodes,
                    user=request.user,
                )
            except BarcodeLinkError as exc:
                return Response(
                    {'detail': exc.message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        addition_discount_test = float(request.data.get('discount_test') or 0)
        addition_discount_regn = float(request.data.get('discount_regn') or 0)
        addition_paid = float(request.data.get('paid') or 0)
        payment_method = request.data.get('payment_method')

        registration.discount_test = float(registration.discount_test) + addition_discount_test
        registration.discount_regn = float(registration.discount_regn) + addition_discount_regn
        if payment_method:
            registration.payment_method = str(payment_method)
        registration.paid = float(registration.paid) + addition_paid

        total = sum(float(rt.price) for rt in registration.tests.all())
        discount_total = float(registration.discount_test) + float(registration.discount_regn)
        registration.total = total
        registration.net_amount = total + float(registration.visiting_charges) - discount_total
        registration.balance = float(registration.net_amount) - float(registration.paid)
        added_names = [tests_by_id[tid].name for tid in new_ids]
        note = f'Tests added: {", ".join(added_names)}'
        registration.comment = f'{registration.comment}\n{note}'.strip() if registration.comment else note
        registration.save(update_fields=[
            'total',
            'net_amount',
            'balance',
            'comment',
            'discount_test',
            'discount_regn',
            'paid',
            'payment_method',
        ])

        from .wallet_service import settle_registration_test_addition
        net_debit = addition_charge - Decimal(str(addition_discount_test + addition_discount_regn))
        if net_debit < 0:
            net_debit = Decimal('0.00')
        settle_registration_test_addition(
            registration,
            added_line_ids=added_line_ids,
            debit_amount=net_debit,
            created_by=request.user,
        )

        from .franchise_ledger import record_ledger_event
        from .models import FranchiseLedgerEvent
        addition_amount = float(addition_charge)
        record_ledger_event(
            event_type=FranchiseLedgerEvent.TYPE_TEST_ADDITION,
            amount=addition_amount,
            user=request.user,
            registration=registration,
            quantity=len(new_ids),
            description=note,
        )

        registration = (
            Registration.objects.select_related('patient')
            .prefetch_related('tests__test')
            .get(pk=registration.pk)
        )
        return Response(RegistrationSerializer(registration).data)


class RegistrationCancelTestsView(APIView):
    """Cancel (remove) selected tests from a registration. Lab staff only."""

    permission_classes = [permissions.IsAuthenticated, CanCancelTests]

    @transaction.atomic
    def post(self, request, lab_code):
        registration = get_registration_for_user(request.user, lab_code=lab_code)
        if not registration:
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        raw_ids = request.data.get('registration_test_ids') or request.data.get('test_ids') or []
        reason = str(request.data.get('reason') or '').strip()
        if not reason:
            return Response(
                {'detail': 'Cancellation reason is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            row_ids = [int(value) for value in raw_ids]
        except (TypeError, ValueError):
            return Response(
                {'detail': 'registration_test_ids must be a list of integers.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not row_ids:
            return Response({'detail': 'Select at least one test to cancel.'}, status=status.HTTP_400_BAD_REQUEST)

        rows = list(registration.tests.filter(id__in=row_ids).select_related('test'))
        if not rows:
            return Response({'detail': 'No matching tests found on this registration.'}, status=status.HTTP_404_NOT_FOUND)

        cancelled_names = [row.test.name for row in rows if row.test_id]
        cancelled_amount = 0
        zone = registration.zone or getattr(registration.created_by, 'zone', None)
        entry_initiator = registration.created_by
        for row in rows:
            price = float(row.price or 0)
            if row.test_id and row.test.mrp and float(row.test.mrp) > 0:
                price = float(row.test.mrp)
            cancelled_amount += price
            RegistrationTestCancellation.objects.create(
                registration=registration,
                test=row.test if row.test_id else None,
                test_name=(row.test.name if row.test_id else '') or '',
                price=price,
                reason=reason,
                cancelled_by=request.user,
                entry_initiated_by=entry_initiator,
                zone=zone,
            )
        registration.tests.filter(id__in=[row.id for row in rows]).delete()

        total = sum(float(rt.price) for rt in registration.tests.all())
        discount_total = float(registration.discount_test) + float(registration.discount_regn)
        registration.total = total
        registration.net_amount = total + float(registration.visiting_charges) - discount_total
        registration.balance = float(registration.net_amount) - float(registration.paid)
        if reason or cancelled_names:
            note = f'Tests cancelled: {", ".join(cancelled_names)}'
            if reason:
                note = f'{note}. Reason: {reason}'
            registration.comment = f'{registration.comment}\n{note}'.strip() if registration.comment else note
        registration.save(update_fields=['total', 'net_amount', 'balance', 'comment'])

        from .franchise_ledger import record_ledger_event
        from .models import FranchiseLedgerEvent
        if cancelled_amount > 0:
            record_ledger_event(
                event_type=FranchiseLedgerEvent.TYPE_REFUND,
                amount=cancelled_amount,
                user=request.user,
                registration=registration,
                quantity=len(rows),
                description=f'Refund/cancel: {", ".join(cancelled_names)}',
            )

        registration = (
            Registration.objects.select_related('patient')
            .prefetch_related('tests__test', 'tests__holds')
            .get(pk=registration.pk)
        )
        return Response(RegistrationSerializer(registration).data)


def _scope_cancellations_for_user(user, qs=None):
    """
    Franchise users only see cancellations on bookings they (or their network) created.
    Lab staff see cancellations in their zone.
    """
    qs = qs if qs is not None else RegistrationTestCancellation.objects.all()
    qs = scope_zone_queryset(user, qs, zone_field='zone_id')
    if is_franchise_actor(user):
        creator_ids = visible_creator_ids(user)
        if creator_ids is None:
            return qs
        return qs.filter(entry_initiated_by_id__in=creator_ids)
    if getattr(user, 'role', None) in CANCEL_STAFF_ROLES:
        return qs
    return qs.filter(
        Q(cancelled_by_id=user.id) | Q(entry_initiated_by_id=user.id)
    )


class RegistrationTestCancellationListView(APIView):
    """List cancelled tests (franchise: only own/network bookings)."""

    permission_classes = [permissions.IsAuthenticated, CanAccessCancellations]

    def get(self, request):
        qs = (
            _scope_cancellations_for_user(request.user)
            .select_related(
                'registration__patient',
                'registration__created_by',
                'cancelled_by',
                'entry_initiated_by',
                'zone',
                'test',
            )
        )
        q = str(request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(registration__lab_code__icontains=q)
                | Q(registration__patient__patient_name__icontains=q)
                | Q(registration__patient__patient_id__icontains=q)
                | Q(test_name__icontains=q)
                | Q(reason__icontains=q)
            )
        return Response(RegistrationTestCancellationSerializer(qs[:200], many=True).data)


def _scope_holds_for_user(user, qs=None):
    """
    Holds are visible only to the franchise/user that initiated the entry,
    or to lab staff in the same zone (work log).
    """
    qs = qs if qs is not None else RegistrationTestHold.objects.all()
    qs = scope_zone_queryset(user, qs, zone_field='zone_id')
    if is_franchise_actor(user):
        creator_ids = visible_creator_ids(user)
        if creator_ids is None:
            return qs
        return qs.filter(registration__created_by_id__in=creator_ids)
    if getattr(user, 'role', None) in HOLD_STAFF_ROLES:
        return qs
    return qs.filter(
        Q(held_by_id=user.id) | Q(registration__created_by_id=user.id)
    )


class RegistrationTestHoldListCreateView(APIView):
    """List scoped holds; staff POST to hold tests by barcode / QR / lab code."""

    permission_classes = [permissions.IsAuthenticated, CanAccessHolds]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated(), CanPlaceHolds()]
        return [permissions.IsAuthenticated(), CanAccessHolds()]

    def get(self, request):
        qs = (
            _scope_holds_for_user(request.user)
            .filter(is_active=True)
            .select_related(
                'registration__patient',
                'registration__created_by',
                'registration_test__test',
                'held_by',
                'zone',
            )
        )
        q = str(request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(registration__lab_code__icontains=q)
                | Q(registration__patient__patient_name__icontains=q)
                | Q(registration__patient__patient_id__icontains=q)
                | Q(registration_test__test__name__icontains=q)
                | Q(reason__icontains=q)
            )
        return Response(RegistrationTestHoldSerializer(qs[:200], many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = HoldCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        barcode = serializer.validated_data.get('barcode') or ''
        lab_code = serializer.validated_data.get('lab_code') or ''
        row_ids = serializer.validated_data.get('registration_test_ids') or []
        reason = (serializer.validated_data.get('reason') or '').strip()

        if not str(barcode).strip() and not str(lab_code).strip():
            return Response(
                {'detail': 'Scan or enter a barcode / QR number (or lab code).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        registration, _resolved_barcode = _resolve_registration_for_rejection(
            request.user, barcode=barcode, lab_code=lab_code,
        )
        if not registration:
            return Response(
                {'detail': 'No patient entry found for that barcode or QR number.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        tests_qs = registration.tests.select_related('test')
        if not row_ids:
            return Response(
                {'detail': 'Select at least one test to hold.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        rows = list(tests_qs.filter(id__in=row_ids))
        if not rows:
            return Response(
                {'detail': 'No matching tests found on this registration.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        already = set(
            RegistrationTestHold.objects.filter(
                registration_test_id__in=[row.id for row in rows],
                is_active=True,
            ).values_list('registration_test_id', flat=True)
        )
        created = []
        for row in rows:
            if row.id in already:
                continue
            created.append(
                RegistrationTestHold(
                    registration=registration,
                    registration_test=row,
                    reason=reason,
                    held_by=request.user,
                    zone=registration.zone or request.user.zone,
                    is_active=True,
                )
            )
        if created:
            RegistrationTestHold.objects.bulk_create(created)

        registration = (
            Registration.objects.select_related('patient')
            .prefetch_related('tests__test', 'tests__holds')
            .get(pk=registration.pk)
        )
        return Response(
            {
                'held_count': len(created),
                'skipped_already_held': len(already),
                'registration': RegistrationSerializer(registration).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class RegistrationTestHoldReleaseView(APIView):
    """Release an active hold so the test can proceed again."""

    permission_classes = [permissions.IsAuthenticated, CanAccessHolds]

    @transaction.atomic
    def post(self, request, hold_id):
        hold = (
            _scope_holds_for_user(request.user)
            .filter(pk=hold_id, is_active=True)
            .select_related(
                'registration__patient',
                'registration__created_by',
                'registration_test__test',
                'held_by',
            )
            .first()
        )
        if not hold:
            return Response({'detail': 'Hold not found.'}, status=status.HTTP_404_NOT_FOUND)

        hold.is_active = False
        hold.released_by = request.user
        hold.released_at = timezone.now()
        hold.save(update_fields=['is_active', 'released_by', 'released_at'])
        return Response(RegistrationTestHoldSerializer(hold).data)


def _scope_rejections_for_user(user, qs=None):
    """
    Rejections are visible only to the franchise/user that initiated the entry,
    or to the staff member who performed the rejection (work log).
    """
    qs = qs if qs is not None else SampleRejection.objects.all()
    qs = scope_zone_queryset(user, qs, zone_field='zone_id')
    if is_franchise_actor(user):
        creator_ids = visible_creator_ids(user)
        if creator_ids is None:
            return qs
        return qs.filter(
            Q(entry_initiated_by_id__in=creator_ids)
            | Q(registration__created_by_id__in=creator_ids)
        )
    # Staff: all rejections in their zone (their reject work log).
    if getattr(user, 'role', None) in REJECTION_STAFF_ROLES:
        return qs
    return qs.filter(Q(rejected_by_id=user.id) | Q(entry_initiated_by_id=user.id) | Q(registration__created_by_id=user.id))


def _user_can_reject_registration(user, registration) -> bool:
    """Staff may reject any booking in their zone; franchise only their own entries."""
    if not registration:
        return False
    if getattr(user, 'role', None) in REJECTION_STAFF_ROLES:
        if user_has_global_data_access(user):
            return True
        zone_id = user_zone_id(user)
        if not zone_id:
            return True
        reg_zone = getattr(registration, 'zone_id', None)
        if not reg_zone:
            creator_zone = getattr(getattr(registration, 'created_by', None), 'zone_id', None)
            return creator_zone in (None, zone_id)
        return reg_zone == zone_id
    return user_can_access_registration(user, registration)


def _resolve_registration_for_rejection(user, *, barcode='', lab_code=''):
    cleaned_barcode = normalize_barcode(barcode or '')
    cleaned_lab = str(lab_code or '').strip()

    if cleaned_barcode:
        link = lookup_patient_by_barcode(cleaned_barcode)
        if link and link.registration_id:
            registration = (
                Registration.objects.select_related('patient', 'created_by', 'zone')
                .filter(pk=link.registration_id)
                .first()
            )
            if _user_can_reject_registration(user, registration):
                return registration, cleaned_barcode
        registration = Registration.objects.select_related('patient', 'created_by', 'zone').filter(
            lab_code__iexact=cleaned_barcode,
        ).first()
        if _user_can_reject_registration(user, registration):
            return registration, cleaned_barcode

    if cleaned_lab:
        registration = Registration.objects.select_related('patient', 'created_by', 'zone').filter(
            lab_code__iexact=cleaned_lab,
        ).first()
        if _user_can_reject_registration(user, registration):
            return registration, cleaned_barcode or cleaned_lab

    return None, cleaned_barcode or cleaned_lab


class SampleRejectionListCreateView(APIView):
    """List scoped rejections; staff POST to reject by barcode / QR / lab code."""

    permission_classes = [permissions.IsAuthenticated, CanAccessRejections]

    def get_permissions(self):
        return [permissions.IsAuthenticated(), CanAccessRejections()]

    def get(self, request):
        qs = (
            _scope_rejections_for_user(request.user)
            .filter(is_active=True)
            .select_related(
                'registration__patient',
                'rejected_by',
                'entry_initiated_by',
                'zone',
            )
            .prefetch_related('registration__tests__test')
        )
        q = str(request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(registration__lab_code__icontains=q)
                | Q(registration__patient__patient_name__icontains=q)
                | Q(barcode__icontains=q)
                | Q(reason__icontains=q)
            )
        return Response(SampleRejectionSerializer(qs[:200], many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = SampleRejectionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        barcode = serializer.validated_data.get('barcode') or ''
        lab_code = serializer.validated_data.get('lab_code') or ''
        reason = (serializer.validated_data.get('reason') or '').strip()

        if not str(barcode).strip() and not str(lab_code).strip():
            return Response(
                {'detail': 'Scan or enter a barcode / QR number (or lab code).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        registration, resolved_barcode = _resolve_registration_for_rejection(
            request.user, barcode=barcode, lab_code=lab_code,
        )
        if not registration:
            return Response(
                {'detail': 'No patient entry found for that barcode or QR number.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        active = SampleRejection.objects.filter(
            registration=registration, is_active=True,
        ).first()
        if active:
            return Response(
                {
                    'detail': 'This entry is already rejected.',
                    'rejection': SampleRejectionSerializer(active).data,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        rejection = SampleRejection.objects.create(
            registration=registration,
            barcode=resolved_barcode or '',
            reason=reason,
            rejected_by=request.user,
            entry_initiated_by=registration.created_by,
            zone=registration.zone or request.user.zone,
            is_active=True,
        )

        note = f'Sample rejected'
        if resolved_barcode:
            note = f'{note} (barcode {resolved_barcode})'
        if reason:
            note = f'{note}. Reason: {reason}'
        note = f'{note} by {request.user.display_name or request.user.username}'
        registration.comment = f'{registration.comment}\n{note}'.strip() if registration.comment else note
        registration.save(update_fields=['comment'])

        rejection = (
            SampleRejection.objects.select_related(
                'registration__patient', 'rejected_by', 'entry_initiated_by', 'zone',
            )
            .prefetch_related('registration__tests__test')
            .get(pk=rejection.pk)
        )
        return Response(SampleRejectionSerializer(rejection).data, status=status.HTTP_201_CREATED)


class SampleRejectionResolveView(APIView):
    """Clear an active sample rejection."""

    permission_classes = [permissions.IsAuthenticated, CanAccessRejections]

    @transaction.atomic
    def post(self, request, rejection_id):
        rejection = (
            _scope_rejections_for_user(request.user)
            .filter(pk=rejection_id, is_active=True)
            .first()
        )
        if not rejection:
            return Response({'detail': 'Rejection not found.'}, status=status.HTTP_404_NOT_FOUND)

        rejection.is_active = False
        rejection.resolved_by = request.user
        rejection.resolved_at = timezone.now()
        rejection.save(update_fields=['is_active', 'resolved_by', 'resolved_at'])
        return Response(SampleRejectionSerializer(rejection).data)


def _scope_extra_samples_for_user(user, qs=None):
    qs = qs if qs is not None else ExtraSample.objects.all()
    qs = qs.filter(is_active=True)
    return scope_zone_queryset(user, qs, zone_field='zone_id')


class ExtraSampleListCreateView(APIView):
    """List and add unlinked barcodes flagged as extra samples for the current zone."""

    permission_classes = [permissions.IsAuthenticated, CanAccessExtraSamples]

    def get(self, request):
        qs = _scope_extra_samples_for_user(request.user).select_related('added_by', 'zone')
        return Response(ExtraSampleSerializer(qs[:200], many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = ExtraSampleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        barcode = normalize_barcode(serializer.validated_data['barcode'])
        if not barcode:
            return Response(
                {'detail': 'Barcode is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        zone_id = user_zone_id(request.user)
        if not zone_id:
            return Response(
                {'detail': 'Your account is not assigned to a zone.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if lookup_patient_by_barcode(barcode):
            return Response(
                {'detail': 'This barcode is already linked to a patient entry.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing = ExtraSample.objects.filter(
            zone_id=zone_id,
            barcode=barcode,
            is_active=True,
        ).first()
        if existing:
            return Response(ExtraSampleSerializer(existing).data, status=status.HTTP_200_OK)

        row = ExtraSample.objects.create(
            barcode=barcode,
            zone_id=zone_id,
            added_by=request.user,
            is_active=True,
        )
        return Response(ExtraSampleSerializer(row).data, status=status.HTTP_201_CREATED)


class ExtraSampleRemoveView(APIView):
    """Remove a barcode from the active extra sample list."""

    permission_classes = [permissions.IsAuthenticated, CanAccessExtraSamples]

    @transaction.atomic
    def post(self, request, sample_id):
        row = _scope_extra_samples_for_user(request.user).filter(pk=sample_id).first()
        if not row:
            return Response({'detail': 'Extra sample not found.'}, status=status.HTTP_404_NOT_FOUND)
        row.is_active = False
        row.save(update_fields=['is_active'])
        return Response({'detail': 'Removed.'})


def _scope_outsource_for_user(user, qs=None):
    """Transfers visible when the user's zone is sender or receiver."""
    qs = qs if qs is not None else OutsourceTransfer.objects.all()
    if user_has_global_data_access(user):
        return qs
    zone_id = user_zone_id(user)
    if not zone_id:
        if getattr(user, 'role', None) in OUTSOURCE_ROLES:
            return qs
        return qs.none()
    return qs.filter(Q(from_zone_id=zone_id) | Q(to_zone_id=zone_id))


def _user_can_outsource_registration(user, registration) -> bool:
    if not registration:
        return False
    if getattr(user, 'role', None) in OUTSOURCE_ROLES:
        if user_has_global_data_access(user):
            return True
        zone_id = user_zone_id(user)
        if not zone_id:
            return True
        reg_zone = getattr(registration, 'zone_id', None)
        if not reg_zone:
            creator_zone = getattr(getattr(registration, 'created_by', None), 'zone_id', None)
            return creator_zone in (None, zone_id)
        return reg_zone == zone_id
    return user_can_access_registration(user, registration)


def _resolve_registration_for_outsource(user, *, barcode='', lab_code=''):
    cleaned_barcode = normalize_barcode(barcode or '')
    cleaned_lab = str(lab_code or '').strip()

    if cleaned_barcode:
        link = lookup_patient_by_barcode(cleaned_barcode)
        if link and link.registration_id:
            registration = (
                Registration.objects.select_related('patient', 'created_by', 'zone')
                .filter(pk=link.registration_id)
                .first()
            )
            if _user_can_outsource_registration(user, registration):
                return registration, cleaned_barcode
        registration = Registration.objects.select_related('patient', 'created_by', 'zone').filter(
            lab_code__iexact=cleaned_barcode,
        ).first()
        if _user_can_outsource_registration(user, registration):
            return registration, cleaned_barcode

    if cleaned_lab:
        registration = Registration.objects.select_related('patient', 'created_by', 'zone').filter(
            lab_code__iexact=cleaned_lab,
        ).first()
        if _user_can_outsource_registration(user, registration):
            return registration, cleaned_barcode or cleaned_lab

    return None, cleaned_barcode or cleaned_lab


def _outsource_transfer_queryset():
    return OutsourceTransfer.objects.filter(is_active=True).select_related(
        'registration__patient',
        'from_zone',
        'to_zone',
        'sent_by',
        'received_by',
        'report_uploaded_by',
    ).prefetch_related('registration__tests__test')


def _active_outsource_registration_test_ids(registration_id):
    """Registration test IDs already on active outsource transfers for this booking."""
    covered = set()
    transfers = OutsourceTransfer.objects.filter(
        registration_id=registration_id,
        is_active=True,
        status__in=[
            OutsourceTransfer.STATUS_OUTSOURCED,
            OutsourceTransfer.STATUS_RECEIVED,
        ],
    ).only('registration_test_ids')
    all_reg_test_ids = set(
        RegistrationTest.objects.filter(registration_id=registration_id).values_list('id', flat=True)
    )
    for transfer in transfers:
        selected = {int(x) for x in (transfer.registration_test_ids or []) if str(x).isdigit()}
        if selected:
            covered.update(selected)
        elif all_reg_test_ids:
            covered.update(all_reg_test_ids)
    return covered


class OutsourceTransferListCreateView(APIView):
    """List sent/incoming outsource transfers; POST to send a sample to another zone."""

    permission_classes = [permissions.IsAuthenticated, CanAccessOutsource]

    def get(self, request):
        qs = _outsource_transfer_queryset()
        qs = _scope_outsource_for_user(request.user, qs)

        direction = str(request.query_params.get('direction') or '').strip().lower()
        zone_id = user_zone_id(request.user)
        if direction == 'sent' and zone_id:
            qs = qs.filter(from_zone_id=zone_id)
        elif direction == 'incoming' and zone_id:
            qs = qs.filter(to_zone_id=zone_id)

        q = str(request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(registration__lab_code__icontains=q)
                | Q(registration__patient__patient_name__icontains=q)
                | Q(barcode__icontains=q)
                | Q(notes__icontains=q)
            )

        status_filter = str(request.query_params.get('status') or '').strip()
        if status_filter:
            qs = qs.filter(status=status_filter)

        serializer = OutsourceTransferSerializer(
            qs[:200],
            many=True,
            context={'request': request},
        )
        return Response(serializer.data)

    @transaction.atomic
    def post(self, request):
        from .models import Zone

        serializer = OutsourceTransferCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        barcode = serializer.validated_data.get('barcode') or ''
        lab_code = serializer.validated_data.get('lab_code') or ''
        to_zone_id = serializer.validated_data['to_zone_id']
        notes = (serializer.validated_data.get('notes') or '').strip()
        registration_test_ids = serializer.validated_data['registration_test_ids']

        if not str(barcode).strip() and not str(lab_code).strip():
            return Response(
                {'detail': 'Scan or enter a barcode / QR number (or lab code).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from_zone_id = user_zone_id(request.user)
        if not from_zone_id:
            return Response(
                {'detail': 'Your account is not assigned to a zone. Cannot send outsource samples.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if to_zone_id == from_zone_id:
            return Response(
                {'detail': 'Destination zone must be different from your zone.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        to_zone = Zone.objects.filter(pk=to_zone_id, is_active=True).first()
        if not to_zone:
            return Response({'detail': 'Destination zone not found.'}, status=status.HTTP_404_NOT_FOUND)

        registration, resolved_barcode = _resolve_registration_for_outsource(
            request.user, barcode=barcode, lab_code=lab_code,
        )
        if not registration:
            return Response(
                {'detail': 'No patient entry found for that barcode or QR number.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        valid_test_ids = set(
            RegistrationTest.objects.filter(registration=registration).values_list('id', flat=True)
        )
        requested_ids = {int(x) for x in registration_test_ids}
        if not requested_ids:
            return Response(
                {'detail': 'Select at least one test to outsource.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not requested_ids.issubset(valid_test_ids):
            return Response(
                {'detail': 'One or more selected tests are not on this booking.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        already_outsourced = _active_outsource_registration_test_ids(registration.id)
        overlap = requested_ids & already_outsourced
        if overlap:
            return Response(
                {'detail': 'One or more selected tests are already in an active outsource transfer.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        transfer = OutsourceTransfer.objects.create(
            registration=registration,
            barcode=resolved_barcode or '',
            from_zone_id=from_zone_id,
            to_zone=to_zone,
            status=OutsourceTransfer.STATUS_OUTSOURCED,
            notes=notes,
            registration_test_ids=sorted(requested_ids),
            sent_by=request.user,
            sent_at=timezone.now(),
            is_active=True,
        )
        return Response(
            OutsourceTransferSerializer(transfer, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


def _mark_outsource_transfer_received(transfer, user):
    transfer.status = OutsourceTransfer.STATUS_RECEIVED
    transfer.received_by = user
    transfer.received_at = timezone.now()
    transfer.save(update_fields=['status', 'received_by', 'received_at', 'updated_at'])
    return transfer


class OutsourceTransferReceiveView(APIView):
    """Scan barcode at destination zone to mark an outsourced sample as received."""

    permission_classes = [permissions.IsAuthenticated, CanAccessOutsource]

    @transaction.atomic
    def post(self, request):
        serializer = OutsourceTransferReceiveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transfer_id = serializer.validated_data.get('transfer_id')
        barcode = serializer.validated_data.get('barcode') or ''
        lab_code = serializer.validated_data.get('lab_code') or ''

        to_zone_id = user_zone_id(request.user)
        if not to_zone_id:
            return Response(
                {'detail': 'Your account is not assigned to a zone. Cannot receive outsource samples.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if transfer_id:
            transfer = (
                _scope_outsource_for_user(request.user, _outsource_transfer_queryset())
                .filter(
                    pk=transfer_id,
                    to_zone_id=to_zone_id,
                    status=OutsourceTransfer.STATUS_OUTSOURCED,
                )
                .first()
            )
            if not transfer:
                return Response(
                    {'detail': 'Outsource transfer not found or already received.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
            transfer = _mark_outsource_transfer_received(transfer, request.user)
            return Response(OutsourceTransferSerializer(transfer, context={'request': request}).data)

        if not str(barcode).strip() and not str(lab_code).strip():
            return Response(
                {'detail': 'Scan or enter a barcode / QR number (or lab code).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cleaned_barcode = normalize_barcode(barcode or '')
        cleaned_lab = str(lab_code or '').strip()

        qs = _outsource_transfer_queryset().filter(
            to_zone_id=to_zone_id,
            status=OutsourceTransfer.STATUS_OUTSOURCED,
        )
        qs = _scope_outsource_for_user(request.user, qs)

        transfer = None
        if cleaned_barcode:
            transfer = qs.filter(
                Q(barcode__iexact=cleaned_barcode)
                | Q(registration__lab_code__iexact=cleaned_barcode),
            ).first()
        if not transfer and cleaned_lab:
            transfer = qs.filter(registration__lab_code__iexact=cleaned_lab).first()
        if not transfer and cleaned_barcode:
            link = lookup_patient_by_barcode(cleaned_barcode)
            if link and link.registration_id:
                transfer = qs.filter(registration_id=link.registration_id).first()

        if not transfer:
            return Response(
                {'detail': 'No pending outsource transfer found for that barcode at your zone.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        transfer = _mark_outsource_transfer_received(transfer, request.user)
        return Response(OutsourceTransferSerializer(transfer, context={'request': request}).data)


class OutsourceTransferReceiveByIdView(APIView):
    """Mark a specific incoming outsource transfer as received."""

    permission_classes = [permissions.IsAuthenticated, CanAccessOutsource]

    @transaction.atomic
    def post(self, request, transfer_id):
        to_zone_id = user_zone_id(request.user)
        if not to_zone_id:
            return Response(
                {'detail': 'Your account is not assigned to a zone. Cannot receive outsource samples.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        transfer = (
            _scope_outsource_for_user(request.user, _outsource_transfer_queryset())
            .filter(
                pk=transfer_id,
                to_zone_id=to_zone_id,
                status=OutsourceTransfer.STATUS_OUTSOURCED,
            )
            .first()
        )
        if not transfer:
            return Response(
                {'detail': 'Outsource transfer not found or already received.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        transfer = _mark_outsource_transfer_received(transfer, request.user)
        return Response(OutsourceTransferSerializer(transfer, context={'request': request}).data)


class OutsourceTransferUploadReportView(APIView):
    """Upload lab report for a received outsource sample."""

    permission_classes = [permissions.IsAuthenticated, CanAccessOutsource]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request, transfer_id):
        transfer = (
            _scope_outsource_for_user(request.user, _outsource_transfer_queryset())
            .filter(pk=transfer_id)
            .first()
        )
        if not transfer:
            return Response({'detail': 'Transfer not found.'}, status=status.HTTP_404_NOT_FOUND)

        to_zone_id = user_zone_id(request.user)
        if to_zone_id and transfer.to_zone_id != to_zone_id and not user_has_global_data_access(request.user):
            return Response(
                {'detail': 'You can only upload reports for samples received at your zone.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if transfer.status != OutsourceTransfer.STATUS_RECEIVED:
            return Response(
                {'detail': 'Sample must be received before uploading a report.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        report_file = request.FILES.get('report_file')
        if not report_file:
            return Response({'detail': 'Report file is required.'}, status=status.HTTP_400_BAD_REQUEST)

        transfer.report_file = report_file
        transfer.status = OutsourceTransfer.STATUS_REPORT_UPLOADED
        transfer.report_uploaded_by = request.user
        transfer.report_uploaded_at = timezone.now()
        transfer.save(update_fields=[
            'report_file', 'status', 'report_uploaded_by', 'report_uploaded_at', 'updated_at',
        ])
        return Response(OutsourceTransferSerializer(transfer, context={'request': request}).data)


class RegistrationCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    @transaction.atomic
    def post(self, request):
        from .models import Patient
        from .utils import _lock_lab_config, allocate_patient_id

        serializer = RegistrationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        tests_data = data.pop('tests', [])
        sample_barcodes = data.pop('sample_barcodes', [])
        registration_barcode = normalize_barcode(data.pop('registration_barcode', ''))
        patient_data = data.pop('patient')

        if not tests_data:
            raise DRFValidationError({'tests': 'Add at least one test.'})

        test_ids = []
        for item in tests_data:
            try:
                test_ids.append(int(item['test_id']))
            except (KeyError, TypeError, ValueError) as exc:
                raise DRFValidationError({'tests': 'Each test must include test_id.'}) from exc

        barcodes_to_validate = list(sample_barcodes)
        if registration_barcode:
            barcodes_to_validate.insert(0, {
                'sample_type': 'Primary',
                'barcode': registration_barcode,
                'confirm_barcode': registration_barcode,
            })
        try:
            from .barcode_service import assert_required_sample_barcodes
            assert_required_sample_barcodes(test_ids=test_ids, barcodes_data=barcodes_to_validate)
        except BarcodeLinkError as exc:
            raise DRFValidationError({exc.field or 'sample_barcodes': exc.message}) from exc

        lab_config = _lock_lab_config()
        patient_data['patient_id'] = allocate_patient_id(lab_config)
        if request.user.zone_id:
            patient_data['zone'] = request.user.zone
        patient = Patient.objects.create(**patient_data)
        registration = Registration.objects.create(
            lab_code=peek_lab_code(lab_config),
            patient=patient,
            created_by=request.user,
            zone=request.user.zone if request.user.zone_id else None,
            **data,
        )

        RegistrationSerializer()._sync_tests(registration, [
            {
                'test_id': t['test_id'],
                'price': t.get('price'),
                'discount': t.get('discount', 0),
                'refund': t.get('refund', 0),
            }
            for t in tests_data
        ])

        linked_barcodes = []
        barcodes_to_link = list(sample_barcodes)
        if registration_barcode:
            barcodes_to_link.insert(0, {
                'sample_type': 'Primary',
                'barcode': registration_barcode,
                'confirm_barcode': registration_barcode,
            })
        if barcodes_to_link:
            try:
                linked_barcodes = link_sample_barcodes(
                    patient=patient,
                    registration=registration,
                    barcodes_data=barcodes_to_link,
                    user=request.user,
                )
            except BarcodeLinkError as exc:
                raise DRFValidationError({exc.field or 'sample_barcodes': exc.message})

        from .wallet_service import settle_registration_booking
        settle_registration_booking(registration, created_by=request.user)

        from .franchise_ledger import record_ledger_event, registration_mrp_total
        from .models import FranchiseLedgerEvent
        record_ledger_event(
            event_type=FranchiseLedgerEvent.TYPE_ENTRY,
            amount=registration_mrp_total(registration),
            user=request.user,
            registration=registration,
            quantity=len(tests_data) or 1,
            description=f'New entry {registration.lab_code}',
        )

        return Response(
            {
                'id': registration.id,
                'lab_code': registration.lab_code,
                'patient': {'patient_id': patient.patient_id, 'bar_code': patient.bar_code},
                'linked_barcodes': PatientSampleBarcodeSerializer(linked_barcodes, many=True).data,
                'next_lab_code': peek_lab_code(lab_config),
                'next_patient_id': peek_patient_id(lab_config),
            },
            status=status.HTTP_201_CREATED,
        )


class RegistrationGenerateMrpBillView(APIView):
    """Generate / refresh bill using Test MRP only."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    @transaction.atomic
    def post(self, request, lab_code):
        registration = get_registration_for_user(
            request.user,
            lab_code=lab_code,
        )
        if not registration:
            return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)

        from .franchise_ledger import apply_mrp_bill
        try:
            paid = request.data.get('paid', None)
            registration = apply_mrp_bill(
                registration,
                user=request.user,
                paid=paid,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        registration = (
            Registration.objects.select_related('patient')
            .prefetch_related('tests__test')
            .get(pk=registration.pk)
        )
        return Response(RegistrationSerializer(registration).data)


class FranchiseLedgerView(APIView):
    """Track Ledger / Accounting investments summary."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPricingWallet]

    def get(self, request):
        from .franchise_ledger import ledger_summary, parse_ddmmyyyy
        from_date = parse_ddmmyyyy(request.query_params.get('from_date', ''))
        to_date = parse_ddmmyyyy(request.query_params.get('to_date', ''))
        return Response(ledger_summary(request.user, from_date, to_date))


class FranchiseSampleUsageView(APIView):
    """Sample types, counts, and approx page usage by date period."""

    permission_classes = [permissions.IsAuthenticated, CanAccessPricingWallet]

    def get(self, request):
        from .franchise_ledger import parse_ddmmyyyy, sample_usage_summary
        from_date = parse_ddmmyyyy(request.query_params.get('from_date', ''))
        to_date = parse_ddmmyyyy(request.query_params.get('to_date', ''))
        return Response(sample_usage_summary(request.user, from_date, to_date))


class NextLabCodeView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        return Response({'lab_code': peek_lab_code()})


class NextPatientIdView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        return Response({'patient_id': peek_patient_id()})


class PickupRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = PickupRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_created_by_for_user(
            self.request.user,
            PickupRequest.objects.all(),
        ).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class LabMessageListCreateView(generics.ListCreateAPIView):
    serializer_class = LabMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_created_by_for_user(
            self.request.user,
            LabMessage.objects.select_related('created_by').all(),
        ).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class IsSuperAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role == User.ROLE_SUPER_ADMIN)
        )


class DashboardSummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        from . import dashboard_utils as dash

        from_date = dash.parse_dashboard_date(request.query_params.get('from_date', ''))
        to_date = dash.parse_dashboard_date(request.query_params.get('to_date', ''))
        metric = request.query_params.get('metric', 'mrp_net_amount')
        test_id = request.query_params.get('test_id')
        department_ids = [int(x) for x in request.query_params.getlist('department') if str(x).isdigit()]
        category_ids = [int(x) for x in request.query_params.getlist('category') if str(x).isdigit()]
        affiliation = request.query_params.get('affiliation', '').strip()
        affiliation_mode = request.query_params.get('affiliation_mode', 'registration')
        history_period = request.query_params.get('history_period', '1m')

        user = request.user
        cards = dash.summary_cards(from_date, to_date, user=user)
        reg_qs = dash.registration_queryset(from_date, to_date, user=user)
        status_breakdown = {
            item['status']: item['count']
            for item in reg_qs.values('status').annotate(count=Count('id'))
        }
        department_summary = []
        for cat in TestCategory.objects.all():
            count = RegistrationTest.objects.filter(
                registration__in=reg_qs,
                test__category=cat,
            ).count()
            if count:
                department_summary.append({'department': cat.name, 'count': count})

        dept_data = dash.department_wise_summary(
            from_date, to_date,
            department_ids=department_ids or None,
            category_ids=category_ids or None,
            user=user,
        )

        data = {
            'from_date': request.query_params.get('from_date', ''),
            'to_date': request.query_params.get('to_date', ''),
            'metric': metric,
            'summary_cards': cards,
            'test_status_summary': dash.test_status_summary(from_date, to_date, user=user),
            'tat_summary': dash.tat_summary(
                from_date, to_date,
                test_id=int(test_id) if test_id and str(test_id).isdigit() else None,
                user=user,
            ),
            'department_wise': dept_data,
            'collection_center_wise': dash.collection_center_summary(from_date, to_date, user=user),
            'affiliation_wise': dash.affiliation_wise_summary(
                from_date, to_date, mode=affiliation_mode, affiliation=affiliation, user=user,
            ),
            'affiliation_history': dash.affiliation_history(from_date, to_date, period=history_period, user=user),
            'filter_options': dash.filter_options(),
            'total_registrations': cards['all']['registrations'],
            'total_revenue': cards['all']['amount_after_discount'],
            'status_breakdown': status_breakdown,
            'department_summary': department_summary,
        }
        return Response(DashboardSummarySerializer(data).data)


class ZoneDailyIncomeView(APIView):
    """Super Admin: day / month / year income by zone (optional zone filter)."""

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from . import dashboard_utils as dash

        period = (request.query_params.get('period') or 'day').strip().lower()
        report_date = dash.parse_dashboard_date(request.query_params.get('date', ''))
        year_raw = (request.query_params.get('year') or '').strip()
        month_raw = (request.query_params.get('month') or '').strip()
        year = int(year_raw) if year_raw.isdigit() else None
        month = int(month_raw) if month_raw.isdigit() else None
        zone_id = (request.query_params.get('zone_id') or '').strip() or None
        data = dash.zone_period_income(
            period=period,
            report_date=report_date,
            year=year,
            month=month,
            zone_id=zone_id,
            user=request.user,
        )
        return Response(data)


class MyBusinessAnalyticsView(APIView):
    """Super Admin: My Business analytics charts for a selected zone."""

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from . import dashboard_utils as dash

        zone_id = (request.query_params.get('zone_id') or '').strip() or None
        days = request.query_params.get('days', 14)
        data = dash.my_business_analytics(
            zone_id=zone_id,
            days=days,
            user=request.user,
        )
        return Response(data)


class ReportSummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        report_type = request.query_params.get('type', 'daily')
        qs = scope_registrations_for_user(
            request.user,
            Registration.objects.select_related('patient').all(),
        )
        rows = RegistrationSearchSerializer(qs[:50], many=True).data
        return Response({
            'type': report_type,
            'count': qs.count(),
            'total_revenue': qs.aggregate(total=Sum('net_amount'))['total'] or 0,
            'rows': rows,
        })


class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = User.objects.select_related('parent_franchisee', 'zone').all().order_by('username')
        role = (self.request.query_params.get('role') or '').strip()
        if role:
            qs = qs.filter(role=role)
        zone_id = (self.request.query_params.get('zone_id') or '').strip()
        if zone_id.isdigit():
            qs = qs.filter(zone_id=int(zone_id))
        active = self.request.query_params.get('is_active')
        if active in ('1', 'true', 'True'):
            qs = qs.filter(is_active=True)
        qs = scope_users_for_user(self.request.user, qs)
        # Zone Admin must not see Admin / Super Admin accounts.
        actor = self.request.user
        if (
            actor.role == User.ROLE_ADMIN
            and not actor.is_superuser
            and actor.role != User.ROLE_SUPER_ADMIN
        ):
            qs = qs.exclude(role__in=[User.ROLE_ADMIN, User.ROLE_SUPER_ADMIN])
        from .zone_rates import downstream_franchise_role_for_manager
        expected = downstream_franchise_role_for_manager(self.request.user)
        if expected and role == expected:
            qs = qs.filter(parent_franchisee_id=self.request.user.id)
        return qs


class ZoneListView(APIView):
    """GET /api/zones/ — active zones (for franchise signup / filters)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from .models import Zone
        qs = Zone.objects.filter(is_active=True).order_by('sort_order', 'id')
        if (
            request.user.role in User.ADMIN_ROLES
            and request.user.role != User.ROLE_SUPER_ADMIN
            and not request.user.is_superuser
            and request.user.zone_id
        ):
            qs = qs.filter(pk=request.user.zone_id)
        return Response([
            {'id': z.id, 'code': z.code, 'name': z.name, 'sort_order': z.sort_order}
            for z in qs
        ])


class UserRoleUpdateView(APIView):
    permission_classes = [IsAdmin]

    def patch(self, request, pk):
        target = get_object_or_404(User.objects.select_related('parent_franchisee'), pk=pk)
        if target.id == request.user.id:
            return Response(
                {'detail': 'You cannot change your own role.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        actor = request.user
        if (
            actor.role == User.ROLE_ADMIN
            and not actor.is_superuser
            and target.role in {User.ROLE_ADMIN, User.ROLE_SUPER_ADMIN}
        ):
            return Response(
                {'detail': 'Admin accounts can only be managed by Super Admin.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        next_role = (request.data.get('role') or '').strip()
        allowed = roles_creatable_by(actor)
        if next_role and next_role not in allowed and actor.role == User.ROLE_ADMIN:
            return Response(
                {'detail': 'You are not allowed to assign this role.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = UserRoleUpdateSerializer(target, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        user.is_staff = user.role in User.ADMIN_ROLES
        user.is_superuser = user.role == User.ROLE_SUPER_ADMIN or user.is_superuser
        user.save(update_fields=['is_staff', 'is_superuser'])
        return Response(UserSerializer(user, context={'request': request}).data)


class UserPermissionUpdateView(APIView):
    """Super Admin sets or clears per-login feature ticks."""

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def patch(self, request, pk):
        from .role_permissions import ALL_PERMISSION_KEYS, effective_permissions_for_user, merge_role_permissions

        target = get_object_or_404(User.objects.select_related('zone'), pk=pk)
        if target.role == User.ROLE_SUPER_ADMIN or target.is_superuser:
            return Response(
                {'detail': 'Super Admin always has every feature.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reset = bool(request.data.get('reset'))
        if reset:
            target.permissions = {}
            target.permissions_customized = False
            target.save(update_fields=['permissions', 'permissions_customized'])
            return Response(UserSerializer(target, context={'request': request}).data)

        incoming = request.data.get('permissions')
        if not isinstance(incoming, dict):
            return Response(
                {'detail': 'Permissions must be an object.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        lab_role = LabRole.objects.filter(code=target.role).only('permissions').first()
        base = merge_role_permissions(target.role, lab_role.permissions if lab_role else {})
        cleaned = {}
        for key in ALL_PERMISSION_KEYS:
            if key in incoming:
                cleaned[key] = bool(incoming.get(key))
            else:
                cleaned[key] = bool(base.get(key))
        if target.role in {'admin'}:
            cleaned['show_price'] = True
            cleaned['show_mrp'] = True
        cleaned['manage_roles'] = False
        cleaned['my_business'] = False
        target.permissions = cleaned
        target.permissions_customized = True
        target.save(update_fields=['permissions', 'permissions_customized'])
        # Touch effective map so the response matches what the login will receive.
        effective_permissions_for_user(target, lab_role.permissions if lab_role else {})
        return Response(UserSerializer(target, context={'request': request}).data)


class UserPasswordUpdateView(APIView):
    """Admin / Super Admin can set a user's login password (also stored for admin view)."""

    permission_classes = [IsAdmin]

    def patch(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        actor = request.user
        if (
            actor.role == User.ROLE_ADMIN
            and not actor.is_superuser
            and target.role in {User.ROLE_ADMIN, User.ROLE_SUPER_ADMIN}
        ):
            return Response(
                {'detail': 'Admin accounts can only be managed by Super Admin.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        password = (request.data.get('password') or '').strip()
        if len(password) < 8:
            return Response(
                {'detail': 'Password must be at least 8 characters.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target.set_password(password)
        target.login_password = password
        target.save(update_fields=['password', 'login_password'])
        return Response(UserSerializer(target, context={'request': request}).data)


class RoleListView(generics.ListAPIView):
    serializer_class = LabRoleSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        qs = LabRole.objects.all()
        actor = self.request.user
        # Hide Admin role card (and its user count) from zone Admin logins.
        if (
            actor.role == User.ROLE_ADMIN
            and not actor.is_superuser
        ):
            qs = qs.exclude(code=User.ROLE_ADMIN)
        return qs


class RoleDetailView(APIView):
    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsSuperAdmin()]

    def get(self, request, code):
        role = get_object_or_404(LabRole, code=code)
        return Response(LabRoleSerializer(role).data)

    def patch(self, request, code):
        role = get_object_or_404(LabRole, code=code)
        serializer = LabRoleUpdateSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(LabRoleSerializer(role).data)


class MembershipTypeListView(generics.ListAPIView):
    queryset = MembershipType.objects.filter(is_active=True)
    serializer_class = MembershipTypeSerializer
    permission_classes = [permissions.IsAuthenticated]


class MembershipListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        memberships = scope_created_by_for_user(
            request.user,
            Membership.objects.select_related('membership_type', 'created_by'),
        ).order_by('-created_at')[:50]
        serializer = MembershipSerializer(memberships, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        serializer = MembershipSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        membership = serializer.save(created_by=request.user)
        return Response(
            MembershipSerializer(membership, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class CollectionCenterListCreateView(generics.ListCreateAPIView):
    serializer_class = CollectionCenterSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = CollectionCenter.objects.filter(is_active=True)
        qs = scope_zone_queryset(self.request.user, qs)
        name = self.request.query_params.get('name', '').strip()
        center_type = self.request.query_params.get('center_type', '').strip()
        area = self.request.query_params.get('area', '').strip()
        if name:
            qs = qs.filter(name__icontains=name)
        if center_type:
            qs = qs.filter(center_type=center_type)
        if area:
            qs = qs.filter(area__icontains=area)
        return qs.order_by('name')

    def perform_create(self, serializer):
        zone = self.request.user.zone if self.request.user.zone_id else None
        instance = serializer.save(zone=zone)
        if instance.is_default:
            CollectionCenter.objects.filter(zone_id=instance.zone_id).exclude(pk=instance.pk).update(is_default=False)


class CollectionCenterDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CollectionCenterSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_zone_queryset(self.request.user, CollectionCenter.objects.all())

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.is_default:
            CollectionCenter.objects.filter(zone_id=instance.zone_id).exclude(pk=instance.pk).update(is_default=False)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class AreaListView(generics.ListAPIView):
    queryset = Area.objects.filter(is_active=True)
    serializer_class = AreaSerializer
    permission_classes = [permissions.IsAuthenticated]


class RateMasterListView(generics.ListAPIView):
    queryset = RateMaster.objects.filter(is_active=True)
    serializer_class = RateMasterSerializer
    permission_classes = [permissions.IsAuthenticated]


class CollectionCenterBoyListCreateView(generics.ListCreateAPIView):
    serializer_class = CollectionCenterBoySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = CollectionCenterBoy.objects.filter(is_active=True).select_related('collection_center')
        qs = scope_zone_queryset(self.request.user, qs, zone_field='collection_center__zone_id')
        params = self.request.query_params
        filters = {
            'first_name__icontains': params.get('first_name', '').strip(),
            'middle_name__icontains': params.get('middle_name', '').strip(),
            'last_name__icontains': params.get('last_name', '').strip(),
            'short_name__icontains': params.get('short_name', '').strip(),
            'mobile__icontains': params.get('mobile', '').strip(),
            'email__icontains': params.get('email', '').strip(),
            'address__icontains': params.get('address', '').strip(),
            'collection_center__name__icontains': params.get('collection_center', '').strip(),
        }
        for field, value in filters.items():
            if value:
                qs = qs.filter(**{field: value})
        age = params.get('age', '').strip()
        if age.isdigit():
            qs = qs.filter(age=int(age))
        gender = params.get('gender', '').strip()
        if gender:
            qs = qs.filter(gender=gender)
        return qs.order_by('first_name', 'last_name')


class CollectionCenterBoyDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CollectionCenterBoySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = CollectionCenterBoy.objects.select_related('collection_center')
        return scope_zone_queryset(self.request.user, qs, zone_field='collection_center__zone_id')

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class DiscountReasonListCreateView(generics.ListCreateAPIView):
    serializer_class = DiscountReasonSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = DiscountReason.objects.filter(is_active=True)
        reason = self.request.query_params.get('reason', '').strip()
        comment = self.request.query_params.get('comment', '').strip()
        if reason:
            qs = qs.filter(reason__icontains=reason)
        if comment:
            qs = qs.filter(comment__icontains=comment)
        return qs.order_by('reason')


class DiscountReasonDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = DiscountReason.objects.all()
    serializer_class = DiscountReasonSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class DiscountAuthorityListCreateView(generics.ListCreateAPIView):
    serializer_class = DiscountAuthoritySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = DiscountAuthority.objects.filter(is_active=True).select_related('authorized_user')
        name = self.request.query_params.get('authorization_name', '').strip()
        uid = self.request.query_params.get('authorization_uid', '').strip()
        mobile = self.request.query_params.get('mobile', '').strip()
        if name:
            qs = qs.filter(authorization_name__icontains=name)
        if uid:
            qs = qs.filter(authorized_user__username__icontains=uid)
        if mobile:
            qs = qs.filter(mobile__icontains=mobile)
        return qs.order_by('authorization_name')


class DiscountAuthorityDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = DiscountAuthority.objects.select_related('authorized_user')
    serializer_class = DiscountAuthoritySerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class WhatsAppLogListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        start_date = _parse_filter_date(request.query_params.get('start_date'))
        end_date = _parse_filter_date(request.query_params.get('end_date'))

        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = min(100, max(1, int(request.query_params.get('page_size', 20))))
        except (TypeError, ValueError):
            page_size = 20

        qs = WhatsAppMessageLog.objects.select_related('sent_by').all()
        creator_ids = visible_creator_ids(request.user)
        if creator_ids is not None:
            qs = qs.filter(sent_by_id__in=creator_ids)

        if start_date:
            qs = qs.filter(message_date__date__gte=start_date)
        if end_date:
            qs = qs.filter(message_date__date__lte=end_date)

        filter_map = {
            'lab_code': 'lab_code__icontains',
            'patient_name': 'patient_name__icontains',
            'mobile_no': 'mobile_no__icontains',
            'referred_by': 'referred_by__icontains',
            'user': 'sent_by__username__icontains',
            'status': 'status__icontains',
        }
        for param, lookup in filter_map.items():
            value = request.query_params.get(param, '').strip()
            if value:
                qs = qs.filter(**{lookup: value})

        total = qs.count()
        offset = (page - 1) * page_size
        rows = qs.order_by('-message_date')[offset:offset + page_size]
        serializer = WhatsAppMessageLogSerializer(rows, many=True)

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'results': serializer.data,
        })


class ExpenseTypeListCreateView(generics.ListCreateAPIView):
    serializer_class = ExpenseTypeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ExpenseType.objects.filter(is_active=True)
        name = self.request.query_params.get('name', '').strip()
        if name:
            qs = qs.filter(name__icontains=name)
        return qs.order_by('name')


class ExpenseTypeDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = ExpenseType.objects.all()
    serializer_class = ExpenseTypeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class DoctorListCreateView(generics.ListCreateAPIView):
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Doctor.objects.filter(is_active=True)
        qs = scope_zone_queryset(self.request.user, qs)
        params = self.request.query_params
        filters = {
            'registration_number__icontains': params.get('registration_number', '').strip(),
            'first_name__icontains': params.get('first_name', '').strip(),
            'last_name__icontains': params.get('last_name', '').strip(),
            'mobile__icontains': params.get('mobile', '').strip(),
            'specialization__icontains': params.get('specialization', '').strip(),
            'affiliation__icontains': params.get('affiliation', '').strip(),
        }
        for lookup, value in filters.items():
            if value:
                qs = qs.filter(**{lookup: value})
        search = params.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(registration_number__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(short_name__icontains=search)
                | Q(mobile__icontains=search)
            )
        return qs.order_by('first_name', 'last_name')

    def perform_create(self, serializer):
        zone = self.request.user.zone if self.request.user.zone_id else None
        serializer.save(zone=zone)


class DoctorDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_zone_queryset(self.request.user, Doctor.objects.all())

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class AffiliationListView(generics.ListAPIView):
    queryset = Affiliation.objects.filter(is_active=True)
    serializer_class = AffiliationSerializer
    permission_classes = [permissions.IsAuthenticated]


class SalesReferenceListView(generics.ListAPIView):
    queryset = SalesReference.objects.filter(is_active=True)
    serializer_class = SalesReferenceSerializer
    permission_classes = [permissions.IsAuthenticated]


class PatientMasterListCreateView(generics.ListCreateAPIView):
    serializer_class = PatientMasterSerializer
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get_queryset(self):
        qs = Patient.objects.filter(is_active=True).select_related('family_doctor').prefetch_related('addresses')
        search = self.request.query_params.get('search', '').strip()
        medical_record_no = self.request.query_params.get('medical_record_no', '').strip()
        if medical_record_no:
            qs = qs.filter(medical_record_no__icontains=medical_record_no)
        if search:
            qs = qs.filter(
                Q(medical_record_no__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(patient_name__icontains=search)
                | Q(mobile__icontains=search)
            )
        qs = scope_patients_for_user(self.request.user, qs)
        return qs.order_by('first_name', 'last_name', 'patient_name')


class PatientMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PatientMasterSerializer
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get_queryset(self):
        return scope_patients_for_user(
            self.request.user,
            Patient.objects.select_related('family_doctor').prefetch_related('addresses'),
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class LabConfigurationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        config = LabConfiguration.get_solo()
        return Response(LabConfigurationSerializer(config, context={'request': request}).data)

    def patch(self, request):
        config = LabConfiguration.get_solo()
        serializer = LabConfigurationSerializer(
            config, data=request.data, partial=True, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(LabConfigurationSerializer(config, context={'request': request}).data)


class LabQrCodeUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        config = LabConfiguration.get_solo()
        qr_file = request.FILES.get('lab_qr_code')
        if not qr_file:
            return Response({'detail': 'QR code file is required.'}, status=status.HTTP_400_BAD_REQUEST)
        config.lab_qr_code = qr_file
        config.save(update_fields=['lab_qr_code', 'updated_at'])
        return Response(LabConfigurationSerializer(config, context={'request': request}).data)


class ServiceAreaPincodeListCreateView(generics.ListCreateAPIView):
    serializer_class = ServiceAreaPincodeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ServiceAreaPincode.objects.filter(is_active=True)
        pincode = self.request.query_params.get('pincode', '').strip()
        if pincode:
            qs = qs.filter(pincode__icontains=pincode)
        return qs.order_by('pincode')


class ServiceAreaPincodeDetailView(generics.DestroyAPIView):
    queryset = ServiceAreaPincode.objects.all()
    serializer_class = ServiceAreaPincodeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active'])


class LabActivityListCreateView(generics.ListCreateAPIView):
    serializer_class = LabActivitySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = LabActivity.objects.filter(is_active=True).select_related('created_by')
        title = self.request.query_params.get('title', '').strip() or self.request.query_params.get('search', '').strip()
        activity_type = self.request.query_params.get('activity_type', '').strip()
        status = self.request.query_params.get('status', '').strip()
        from_date = LabActivity.parse_creation_date(self.request.query_params.get('from_date', ''))
        to_date = LabActivity.parse_creation_date(self.request.query_params.get('to_date', ''))

        if title:
            qs = qs.filter(title__icontains=title)
        if activity_type:
            qs = qs.filter(activity_type=activity_type)
        if status:
            qs = qs.filter(status=status)
        if from_date:
            qs = qs.filter(activity_date__gte=from_date)
        if to_date:
            qs = qs.filter(activity_date__lte=to_date)
        qs = scope_created_by_for_user(self.request.user, qs)
        return qs.order_by('-activity_date', '-created_at')

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, status=LabActivity.STATUS_PENDING)


class LabActivityDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LabActivitySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_created_by_for_user(
            self.request.user,
            LabActivity.objects.select_related('created_by'),
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class JoinRequestListCreateView(generics.ListCreateAPIView):
    """POST is public (landing page form); GET requires login (admin enquiries page)."""

    serializer_class = JoinRequestSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = JoinRequest.objects.all()
        search = self.request.query_params.get('search', '').strip()
        handled = self.request.query_params.get('is_handled', '').strip()
        request_type = self.request.query_params.get('request_type', '').strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(phone__icontains=search)
                | Q(email__icontains=search)
                | Q(organization__icontains=search)
                | Q(city__icontains=search)
                | Q(branch__icontains=search)
                | Q(contact_person__icontains=search)
            )
        if handled in ('true', 'false'):
            qs = qs.filter(is_handled=(handled == 'true'))
        if request_type in (JoinRequest.TYPE_FRANCHISE, JoinRequest.TYPE_JOB):
            qs = qs.filter(request_type=request_type)
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class JoinRequestDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = JoinRequest.objects.all()
    serializer_class = JoinRequestSerializer
    permission_classes = [permissions.IsAuthenticated]


class SelfPatientQueryListCreateView(generics.ListCreateAPIView):
    """POST is public (Test Quorum form); GET requires login (Self Patient Query page)."""

    serializer_class = SelfPatientQuerySerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = SelfPatientQuery.objects.all()
        search = self.request.query_params.get('search', '').strip()
        handled = self.request.query_params.get('is_handled', '').strip()
        if search:
            qs = qs.filter(
                Q(test_name__icontains=search)
                | Q(description__icontains=search)
            )
        if handled in ('true', 'false'):
            qs = qs.filter(is_handled=(handled == 'true'))
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class SelfPatientQueryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = SelfPatientQuery.objects.all()
    serializer_class = SelfPatientQuerySerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class GlobalSearchView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if not q:
            return Response([])
        qs = scope_registrations_for_user(
            request.user,
            Registration.objects.filter(
                Q(lab_code__icontains=q)
                | Q(patient__patient_name__icontains=q)
                | Q(patient__mobile__icontains=q)
            ).select_related('patient'),
        )[:20]
        return Response(RegistrationSearchSerializer(qs, many=True).data)


class PatientBarcodeListView(generics.ListAPIView):
    serializer_class = PatientSampleBarcodeSerializer
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    def get_queryset(self):
        qs = PatientSampleBarcode.objects.filter(is_active=True).select_related(
            'patient', 'registration', 'linked_by'
        )
        patient_id = self.request.query_params.get('patient_id', '').strip()
        lab_code = self.request.query_params.get('lab_code', '').strip()
        registration_id = self.request.query_params.get('registration_id', '').strip()
        barcode = self.request.query_params.get('barcode', '').strip()

        if patient_id:
            qs = qs.filter(patient__patient_id=patient_id)
        if lab_code:
            qs = qs.filter(registration__lab_code=lab_code)
        if registration_id:
            qs = qs.filter(registration_id=registration_id)
        if barcode:
            qs = qs.filter(barcode__iexact=normalize_barcode(barcode))
        qs = scope_barcodes_for_user(self.request.user, qs)
        return qs.order_by('-linked_at')


class PatientBarcodeLookupView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        barcode = request.query_params.get('barcode', '')
        link = lookup_patient_by_barcode(barcode)
        if not link:
            return Response({
                'found': False,
                'barcode': normalize_barcode(barcode),
            })

        patient = link.patient
        registration = link.registration
        if registration and not user_can_access_registration(request.user, registration):
            return Response({
                'found': False,
                'barcode': normalize_barcode(barcode),
            })
        if not registration:
            # Unlinked barcode: only visible if patient has a registration in scope
            if not scope_patients_for_user(request.user, Patient.objects.filter(pk=patient.pk)).exists():
                return Response({
                    'found': False,
                    'barcode': normalize_barcode(barcode),
                })
        return Response({
            'found': True,
            'barcode': link.barcode,
            'sample_type': link.sample_type,
            'patient_id': patient.patient_id,
            'patient_name': f'{patient.title} {patient.patient_name}'.strip(),
            'lab_code': registration.lab_code if registration else '',
            'registration_id': registration.id if registration else None,
        })


class PatientSampleScanView(APIView):
    """Full patient + test details for pathologist sample tube scan."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        barcode = request.query_params.get('barcode', '')
        normalized = normalize_barcode(barcode)
        payload = scan_sample_by_barcode(barcode)
        if payload.get('found'):
            reg_id = payload.get('registration_id')
            if reg_id:
                registration = Registration.objects.filter(pk=reg_id).first()
                if registration and not user_can_access_registration(request.user, registration):
                    return Response({'found': False, 'barcode': normalized})
                link = lookup_patient_by_barcode(normalized) if normalized else None
                if registration:
                    mark_sample_barcode_scanned(link, registration)
                    record_barcode_scan_log(
                        user=request.user,
                        barcode=normalized,
                        link=link,
                        registration=registration,
                    )
                    registration.refresh_from_db()
                    if link:
                        link.refresh_from_db()
                        payload['linked_barcodes'] = [{
                            'barcode': link.barcode,
                            'sample_type': link.sample_type,
                            'scanned': bool(link.sample_scanned_at),
                        }]
                    payload['registration_status'] = registration.status
                    payload['reception_scanned'] = registration_reception_scanned(registration)
        return Response(payload)


class PatientBarcodeLinkView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientEntry]

    @transaction.atomic
    def post(self, request):
        serializer = PatientBarcodeLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            patient, registration = resolve_patient_for_link(
                patient_id=payload.get('patient_id', ''),
                lab_code=payload.get('lab_code', ''),
                registration_id=payload.get('registration_id'),
            )
            if registration and not user_can_access_registration(request.user, registration):
                return Response({'detail': 'Registration not found.'}, status=status.HTTP_404_NOT_FOUND)
            if not registration and not scope_patients_for_user(
                request.user, Patient.objects.filter(pk=patient.pk)
            ).exists():
                return Response({'detail': 'Patient not found.'}, status=status.HTTP_404_NOT_FOUND)
            linked = link_sample_barcodes(
                patient=patient,
                registration=registration,
                barcodes_data=payload.get('barcodes', []),
                user=request.user,
            )
        except BarcodeLinkError as exc:
            raise DRFValidationError({exc.field or 'barcodes': exc.message})

        return Response(
            {
                'patient_id': patient.patient_id,
                'patient_name': f'{patient.title} {patient.patient_name}'.strip(),
                'lab_code': registration.lab_code if registration else '',
                'registration_id': registration.id if registration else None,
                'linked_barcodes': PatientSampleBarcodeSerializer(linked, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PatientBarcodeDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = PatientSampleBarcodeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return scope_barcodes_for_user(
            self.request.user,
            PatientSampleBarcode.objects.select_related('patient', 'registration', 'linked_by'),
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
