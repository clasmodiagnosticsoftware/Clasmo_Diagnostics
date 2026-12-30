from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Zone(models.Model):
    """Geographic operating zone — data and users stay isolated per zone."""

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=100)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'{self.name} ({self.code})'


class User(AbstractUser):
    ROLE_USER = 'user'
    ROLE_ADMIN = 'admin'
    ROLE_SUPER_ADMIN = 'super_admin'
    ROLE_TECHNICIAN = 'technician'
    ROLE_PATHOLOGIST = 'pathologist'
    ROLE_HR = 'hr'
    ROLE_RECEPTIONIST = 'receptionist'
    ROLE_SUPER_FRANCHISEE = 'super_franchisee'
    ROLE_FRANCHISEE = 'franchisee'
    ROLE_SUB_FRANCHISE = 'sub_franchise'
    ROLE_CHOICES = [
        (ROLE_USER, 'User'),
        (ROLE_SUPER_ADMIN, 'Super Admin'),
        (ROLE_ADMIN, 'Admin'),
        (ROLE_HR, 'HR'),
        (ROLE_PATHOLOGIST, 'Pathologist'),
        (ROLE_TECHNICIAN, 'Technician'),
        (ROLE_RECEPTIONIST, 'Receptionist'),
        (ROLE_SUPER_FRANCHISEE, 'Supreme'),
        (ROLE_FRANCHISEE, 'Prime'),
        (ROLE_SUB_FRANCHISE, 'Sub-Franchise'),
    ]
    CLINICAL_ROLES = {ROLE_ADMIN, ROLE_SUPER_ADMIN, ROLE_TECHNICIAN, ROLE_PATHOLOGIST}
    ADMIN_ROLES = {ROLE_ADMIN, ROLE_SUPER_ADMIN}
    FRANCHISE_ROLES = {ROLE_SUPER_FRANCHISEE, ROLE_FRANCHISEE, ROLE_SUB_FRANCHISE}
    PARENT_REQUIRED_ROLES = {ROLE_FRANCHISEE, ROLE_SUB_FRANCHISE}
    SIGNUP_ROLES = {
        ROLE_ADMIN,
        ROLE_HR,
        ROLE_PATHOLOGIST,
        ROLE_TECHNICIAN,
        ROLE_USER,
        ROLE_RECEPTIONIST,
        ROLE_SUPER_FRANCHISEE,
        ROLE_FRANCHISEE,
        ROLE_SUB_FRANCHISE,
    }

    def has_global_data_access(self) -> bool:
        """Cross-zone visibility for Super Admin (and Django superusers)."""
        return bool(self.is_superuser or self.role == self.ROLE_SUPER_ADMIN)

    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default=ROLE_USER)
    display_name = models.CharField(max_length=100, blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    lab_code = models.CharField(max_length=20, default='202505017')
    save_credentials = models.BooleanField(default=False)
    save_info = models.BooleanField(default=False)
    # Last password set via signup / admin reset — visible only to Super Admin & Admin.
    login_password = models.CharField(max_length=128, blank=True, default='')
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users',
        help_text='Operating zone for this account. Data is isolated by zone.',
    )
    parent_franchisee = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='franchise_children',
        help_text='Parent Supreme or Prime account in the management chain.',
    )
    permissions = models.JSONField(
        default=dict,
        blank=True,
        help_text='Per-login feature ticks. Used when permissions_customized is true.',
    )
    permissions_customized = models.BooleanField(
        default=False,
        help_text='When true, this login uses its own feature ticks instead of the role defaults.',
    )

    def expected_parent_role(self):
        if self.role == self.ROLE_FRANCHISEE:
            return self.ROLE_SUPER_FRANCHISEE
        if self.role == self.ROLE_SUB_FRANCHISE:
            return self.ROLE_FRANCHISEE
        return None

    def __str__(self):
        return self.display_name or self.username


class LoginLog(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='login_logs',
    )
    username_attempt = models.CharField(max_length=150)
    success = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        status = 'success' if self.success else 'failed'
        return f'{self.username_attempt} ({status})'


class LabRole(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    permissions = models.JSONField(default=dict)
    is_system = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class TestCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Test(models.Model):
    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=50, blank=True)
    test_code = models.CharField(max_length=50, blank=True)
    mrp = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text='Patient MRP.',
    )
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='B2B / franchise rate.',
    )
    sample_type = models.CharField(max_length=150, blank=True)
    tat = models.CharField(
        max_length=80, blank=True,
        help_text='Turnaround time to release report (e.g. 24 hrs).',
    )
    volume_ml = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
        help_text='Sample volume in ml.',
    )
    report_note = models.TextField(
        blank=True,
        help_text='NOTE block shown on sample / final report for this test.',
    )
    report_comments = models.TextField(
        blank=True,
        help_text='Comments block shown on sample / final report for this test.',
    )
    clinical_significance = models.TextField(
        blank=True,
        help_text='Clinical significance text for this test report.',
    )
    report_extra_sections = models.JSONField(
        default=dict,
        blank=True,
        help_text='Extra titled report sections, e.g. Interpretation, USES, Abnormal findings.',
    )
    category = models.ForeignKey(
        TestCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='tests'
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text='False when removed from catalog but kept for past bookings/results.',
    )

    def __str__(self):
        return self.name


class TestPackage(models.Model):
    """Combo / package shown in Package Lists."""

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    mrp = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text='Profile MRP shown to the patient.',
    )
    rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text='Profile rate charged for this combination.',
    )
    is_active = models.BooleanField(default=True)
    tests = models.ManyToManyField(Test, blank=True, related_name='packages')
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name

    @property
    def test_count(self):
        return self.tests.count()


class ReportFormatAsset(models.Model):
    """Demo / sample report PDF or image for Reports Format."""

    TYPE_PDF = 'pdf'
    TYPE_IMAGE = 'image'
    TYPE_CHOICES = [
        (TYPE_PDF, 'PDF'),
        (TYPE_IMAGE, 'Image'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='report-formats/', blank=True, null=True)
    external_url = models.URLField(blank=True)
    file_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_PDF)
    test = models.ForeignKey(
        'Test',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='report_formats',
        help_text='Optional link to the catalog test this sample report belongs to.',
    )
    is_demo = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'title']
        verbose_name = 'Report format asset'

    def __str__(self):
        return self.title


class Patient(models.Model):
    PATIENT_TYPES = [('O.P.D.', 'O.P.D.'), ('I.P.D.', 'I.P.D.'), ('Corporate', 'Corporate')]
    TITLES = [
        ('Mr.', 'Mr.'), ('Ms.', 'Ms.'), ('Mrs.', 'Mrs.'), ('MT.', 'MT.'),
        ('Dr.', 'Dr.'), ('Master', 'Master'), ('B/O', 'B/O'), ('Baby', 'Baby'),
    ]
    GENDERS = [('male', 'Male'), ('female', 'Female'), ('none', 'None')]
    MARITAL_STATUSES = [
        ('married', 'Married'),
        ('unmarried', 'Unmarried'),
        ('divorced', 'Divorced'),
        ('widow', 'Widow'),
    ]
    BLOOD_GROUPS = [
        ('A +ve', 'A +ve'), ('A -ve', 'A -ve'),
        ('B +ve', 'B +ve'), ('B -ve', 'B -ve'),
        ('AB +ve', 'AB +ve'), ('AB -ve', 'AB -ve'),
        ('O +ve', 'O +ve'), ('O -ve', 'O -ve'),
    ]
    AGE_UNITS = [('yr', 'Yr'), ('month', 'Month'), ('day', 'Day')]
    PRIMARY_TEL_TYPES = [
        ('office', 'TelePhone office'),
        ('residence', 'Telephone Res'),
        ('mobile', 'TelePhone Mobile'),
    ]
    ADDRESS_TYPES = [('office', 'Office'), ('residence', 'Residence')]

    patient_type = models.CharField(max_length=20, choices=PATIENT_TYPES, default='O.P.D.')
    title = models.CharField(max_length=10, choices=TITLES, default='Mr.')
    patient_name = models.CharField(max_length=200)
    first_name = models.CharField(max_length=100, blank=True)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    short_name = models.CharField(max_length=50, blank=True)
    gender = models.CharField(max_length=10, choices=GENDERS, default='male')
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    email2 = models.EmailField(blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    patient_id = models.CharField(max_length=50, blank=True)
    medical_record_no = models.CharField(max_length=50, unique=True, null=True, blank=True)
    bar_code = models.CharField(max_length=50, blank=True)
    date_of_birth = models.CharField(max_length=20, blank=True)
    age_years = models.PositiveIntegerField(default=0)
    age_months = models.PositiveIntegerField(default=0)
    age_days = models.PositiveIntegerField(default=0)
    age_unit = models.CharField(max_length=10, choices=AGE_UNITS, default='yr')
    marital_status = models.CharField(max_length=20, choices=MARITAL_STATUSES, blank=True)
    blood_group = models.CharField(max_length=10, choices=BLOOD_GROUPS, blank=True)
    family_doctor = models.ForeignKey(
        'Doctor', on_delete=models.SET_NULL, null=True, blank=True, related_name='patients'
    )
    religion = models.CharField(max_length=100, blank=True)
    telephone_office = models.CharField(max_length=30, blank=True)
    telephone_residence = models.CharField(max_length=30, blank=True)
    primary_tel_type = models.CharField(max_length=20, choices=PRIMARY_TEL_TYPES, blank=True)
    master_comment = models.TextField(blank=True)
    insurance_id = models.CharField(max_length=100, blank=True)
    insurance_company = models.CharField(max_length=200, blank=True)
    insurance_start_date = models.CharField(max_length=20, blank=True)
    insurance_expiry_date = models.CharField(max_length=20, blank=True)
    other_data_comment = models.TextField(blank=True)
    doctor_name = models.CharField(max_length=200, blank=True)
    affiliation = models.CharField(max_length=200, blank=True)
    collection_center = models.CharField(max_length=200, default='CLASMO Diagnostics pvt')
    sample_collected_at = models.CharField(max_length=200, blank=True)
    collection_round_boy = models.CharField(max_length=200, blank=True)
    send_result_sms = models.BooleanField(default=False)
    is_register = models.BooleanField(default=False)
    home_collection = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='patients',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.title} {self.display_name}'.strip()

    @property
    def display_name(self):
        if self.first_name or self.last_name:
            parts = [self.first_name, self.middle_name, self.last_name]
            return ' '.join(part for part in parts if part).strip()
        return self.patient_name

    def sync_computed_fields(self):
        if self.first_name or self.middle_name or self.last_name:
            self.patient_name = self.display_name
        if self.family_doctor_id:
            self.doctor_name = self.family_doctor.full_name
        default_address = self.addresses.filter(is_default=True).first() or self.addresses.first()
        if default_address:
            lines = [default_address.address_line1, default_address.address_line2, default_address.address_line3]
            self.address = ', '.join(line for line in lines if line)
            self.city = default_address.city or self.city


class PatientAddress(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='addresses')
    address_line1 = models.CharField(max_length=200, blank=True)
    address_line2 = models.CharField(max_length=200, blank=True)
    address_line3 = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    address_type = models.CharField(
        max_length=20, choices=Patient.ADDRESS_TYPES, default='residence', blank=True
    )
    is_default = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.address_line1 or f'Address {self.id}'


class Registration(models.Model):
    STATUS_REGISTERED = 'Registered'
    STATUS_COLLECTION = 'Collection'
    STATUS_RESULT_READY = 'Result Ready'
    STATUS_PRINTED = 'Printed'
    STATUS_CHOICES = [
        (STATUS_REGISTERED, 'Registered'),
        (STATUS_COLLECTION, 'Collection'),
        (STATUS_RESULT_READY, 'Result Ready'),
        (STATUS_PRINTED, 'Printed'),
    ]

    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('credit', 'Credit Card'),
        ('debit', 'Debit Card'),
        ('cheque', 'Cheque'),
        ('others', 'Others'),
    ]

    lab_code = models.CharField(max_length=20, unique=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='registrations')
    registration_date = models.DateTimeField(default=timezone.now)
    collection_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_REGISTERED)
    comment = models.TextField(blank=True)
    clinical_pdf = models.FileField(upload_to='clinical-history/', blank=True, null=True)
    urgency = models.BooleanField(default=False)
    discount_test = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_regn = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_type = models.CharField(max_length=5, default='Amt')
    discount_reason = models.CharField(max_length=100, blank=True)
    discount_authorization = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    visiting_charges = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    recovery_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bill_receipt_no = models.CharField(max_length=50, blank=True)
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='registrations',
    )
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.lab_code


class RegistrationTest(models.Model):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name='tests')
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refund = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f'{self.registration.lab_code} - {self.test.name}'


class RegistrationTestHold(models.Model):
    """Active hold on a registration test, visible to lab staff across the zone."""

    registration = models.ForeignKey(
        Registration, on_delete=models.CASCADE, related_name='test_holds',
    )
    registration_test = models.ForeignKey(
        RegistrationTest, on_delete=models.CASCADE, related_name='holds',
    )
    reason = models.CharField(max_length=255, blank=True)
    held_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='holds_placed',
    )
    held_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)
    released_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='holds_released',
    )
    released_at = models.DateTimeField(null=True, blank=True)
    zone = models.ForeignKey(
        Zone, on_delete=models.SET_NULL, null=True, blank=True, related_name='test_holds',
    )

    class Meta:
        ordering = ['-held_at', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['registration_test'],
                condition=models.Q(is_active=True),
                name='unique_active_hold_per_registration_test',
            ),
        ]
        indexes = [
            models.Index(fields=['is_active', 'zone', '-held_at']),
        ]

    def __str__(self):
        test_name = self.registration_test.test.name if self.registration_test_id else 'test'
        return f'Hold {self.registration.lab_code} / {test_name}'


class RegistrationTestCancellation(models.Model):
    """
    Log of a cancelled registration test.
    Visible to the franchise/user who created the booking (entry initiator),
    and to lab staff in the same zone.
    """

    registration = models.ForeignKey(
        Registration, on_delete=models.CASCADE, related_name='test_cancellations',
    )
    test = models.ForeignKey(
        Test, on_delete=models.SET_NULL, null=True, blank=True, related_name='cancellations',
    )
    test_name = models.CharField(max_length=255, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reason = models.CharField(max_length=500, blank=True)
    cancelled_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='test_cancellations_made',
    )
    cancelled_at = models.DateTimeField(auto_now_add=True)
    entry_initiated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='test_cancellations_on_entries',
        help_text='User/franchise who created the registration (visibility scope).',
    )
    zone = models.ForeignKey(
        Zone, on_delete=models.SET_NULL, null=True, blank=True, related_name='test_cancellations',
    )

    class Meta:
        ordering = ['-cancelled_at', '-id']
        indexes = [
            models.Index(fields=['zone', '-cancelled_at']),
            models.Index(fields=['entry_initiated_by', '-cancelled_at']),
            models.Index(fields=['registration', '-cancelled_at']),
        ]

    def __str__(self):
        return f'Cancel {self.registration.lab_code} / {self.test_name or "test"}'


class SampleRejection(models.Model):
    """Sample / booking rejection placed by lab staff; visible to entry initiator."""

    registration = models.ForeignKey(
        Registration, on_delete=models.CASCADE, related_name='sample_rejections',
    )
    barcode = models.CharField(max_length=100, blank=True, db_index=True)
    reason = models.CharField(max_length=500, blank=True)
    rejected_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sample_rejections_made',
    )
    rejected_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)
    resolved_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sample_rejections_resolved',
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    entry_initiated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sample_rejections_on_entries',
        help_text='User/franchise who created the registration (visibility scope).',
    )
    zone = models.ForeignKey(
        Zone, on_delete=models.SET_NULL, null=True, blank=True, related_name='sample_rejections',
    )

    class Meta:
        ordering = ['-rejected_at', '-id']
        indexes = [
            models.Index(fields=['is_active', 'zone', '-rejected_at']),
            models.Index(fields=['is_active', 'entry_initiated_by', '-rejected_at']),
        ]

    def __str__(self):
        return f'Rejection {self.registration.lab_code} / {self.barcode or "—"}'


class ExtraSample(models.Model):
    """Unlinked barcode flagged at scan time for follow-up collection."""

    barcode = models.CharField(max_length=100, db_index=True)
    zone = models.ForeignKey(
        Zone, on_delete=models.CASCADE, related_name='extra_samples',
    )
    added_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='extra_samples_added',
    )
    added_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ['-added_at', '-id']
        indexes = [
            models.Index(fields=['is_active', 'zone', '-added_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['zone', 'barcode'],
                condition=models.Q(is_active=True),
                name='uniq_active_extra_sample_barcode_per_zone',
            ),
        ]

    def __str__(self):
        return f'Extra sample {self.barcode}'


class OutsourceTransfer(models.Model):
    """Inter-zone sample outsource: send from one branch zone to another."""

    STATUS_PENDING = 'pending'
    STATUS_OUTSOURCED = 'outsourced'
    STATUS_RECEIVED = 'received'
    STATUS_REPORT_UPLOADED = 'report_uploaded'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_OUTSOURCED, 'Outsourced'),
        (STATUS_RECEIVED, 'Received'),
        (STATUS_REPORT_UPLOADED, 'Report uploaded'),
    ]

    registration = models.ForeignKey(
        Registration, on_delete=models.CASCADE, related_name='outsource_transfers',
    )
    barcode = models.CharField(max_length=100, blank=True, db_index=True)
    from_zone = models.ForeignKey(
        Zone, on_delete=models.PROTECT, related_name='outsource_sent',
    )
    to_zone = models.ForeignKey(
        Zone, on_delete=models.PROTECT, related_name='outsource_received',
    )
    status = models.CharField(
        max_length=30, choices=STATUS_CHOICES, default=STATUS_OUTSOURCED, db_index=True,
    )
    notes = models.CharField(max_length=500, blank=True)
    registration_test_ids = models.JSONField(default=list, blank=True)
    sent_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='outsource_sent',
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    received_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='outsource_received_by',
    )
    received_at = models.DateTimeField(null=True, blank=True)
    report_file = models.FileField(upload_to='outsource-reports/', null=True, blank=True)
    report_uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='outsource_reports_uploaded',
    )
    report_uploaded_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-sent_at', '-created_at', '-id']
        indexes = [
            models.Index(fields=['is_active', 'from_zone', 'status', '-sent_at']),
            models.Index(fields=['is_active', 'to_zone', 'status', '-sent_at']),
            models.Index(fields=['barcode', 'is_active']),
        ]

    def __str__(self):
        return f'Outsource {self.registration.lab_code} {self.from_zone_id}→{self.to_zone_id} ({self.status})'


class PatientSampleBarcode(models.Model):
    """Links a preprinted physical barcode label to a patient / registration sample."""

    barcode = models.CharField(max_length=100, unique=True, db_index=True)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='sample_barcodes')
    registration = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='linked_barcodes',
    )
    sample_type = models.CharField(max_length=100, blank=True)
    linked_test_ids = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    linked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='linked_sample_barcodes',
    )
    linked_at = models.DateTimeField(auto_now_add=True)
    sample_scanned_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-linked_at']
        indexes = [
            models.Index(fields=['patient', 'sample_type']),
            models.Index(fields=['registration', 'sample_type']),
        ]

    def __str__(self):
        return f'{self.barcode} → {self.patient.patient_id or self.patient_id}'


class BarcodeScanLog(models.Model):
    """Audit log of QR / barcode tube scans at reception and sample workflow."""

    barcode = models.CharField(max_length=100, db_index=True)
    zone = models.ForeignKey(
        Zone, on_delete=models.CASCADE, related_name='barcode_scan_logs',
    )
    registration = models.ForeignKey(
        Registration,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='barcode_scan_logs',
    )
    lab_code = models.CharField(max_length=20, blank=True, db_index=True)
    patient_name = models.CharField(max_length=200, blank=True)
    sample_type = models.CharField(max_length=100, blank=True)
    scanned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='barcode_scan_logs',
    )
    scanned_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-scanned_at', '-id']
        indexes = [
            models.Index(fields=['zone', '-scanned_at']),
        ]

    def __str__(self):
        return f'{self.barcode} @ {self.scanned_at:%Y-%m-%d %H:%M}'


class PickupRequest(models.Model):
    patient_name = models.CharField(max_length=200)
    mobile = models.CharField(max_length=20)
    address = models.TextField()
    pickup_date = models.DateField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.patient_name} - {self.pickup_date}'


class LabMessage(models.Model):
    message = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message[:50]


class TestParameter(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='parameters')
    parameter_name = models.CharField(max_length=200)
    unit = models.CharField(max_length=50, blank=True)
    reference_range_male = models.CharField(max_length=200, blank=True)
    reference_range_female = models.CharField(max_length=200, blank=True)
    reference_range_child = models.CharField(max_length=200, blank=True)
    reference_range_adult = models.CharField(max_length=200, blank=True)
    reference_range_newborn = models.CharField(max_length=200, blank=True)
    reference_range_visible = models.JSONField(
        default=dict,
        blank=True,
        help_text='Which ranges print on the report format: newborn, child, male, female, adult.',
    )
    reference_range_display = models.TextField(
        blank=True,
        help_text='Full multi-line reference block for sample reports (BIOLOGICAL REFERENCE RANGE column).',
    )
    critical_low = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    critical_high = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    sample_value = models.TextField(blank=True, help_text='Example / narrative result shown on Sample Report')
    method = models.CharField(max_length=100, blank=True)
    formula = models.TextField(
        blank=True,
        help_text='Optional calculation using other parameter names, e.g. (Urea) / 2.14',
    )
    analyzer_code = models.CharField(
        max_length=40,
        blank=True,
        db_index=True,
        help_text='Instrument / hematology analyzer analyte code (e.g. HGB, WBC, PLT)',
    )
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['test__name', 'sort_order', 'parameter_name']
        constraints = [
            models.UniqueConstraint(
                fields=['test', 'parameter_name'],
                name='unique_parameter_per_test',
            ),
        ]
        indexes = [
            models.Index(fields=['test', 'is_active']),
        ]

    def __str__(self):
        return f'{self.test.name} - {self.parameter_name}'


class Report(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ENTERED = 'entered'
    STATUS_VERIFIED = 'verified'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ENTERED, 'Entered'),
        (STATUS_VERIFIED, 'Verified'),
    ]

    registration = models.OneToOneField(
        Registration, on_delete=models.CASCADE, related_name='clinical_report'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    entered_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_entered'
    )
    verified_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_verified'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Report {self.registration.lab_code}'


class ReportValue(models.Model):
    FLAG_NORMAL = 'Normal'
    FLAG_HIGH = 'High'
    FLAG_LOW = 'Low'
    FLAG_CRITICAL = 'Critical'
    FLAG_CHOICES = [
        (FLAG_NORMAL, 'Normal'),
        (FLAG_HIGH, 'High'),
        (FLAG_LOW, 'Low'),
        (FLAG_CRITICAL, 'Critical'),
    ]

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name='values')
    parameter = models.ForeignKey(TestParameter, on_delete=models.PROTECT, related_name='report_values')
    value = models.CharField(max_length=100)
    locked = models.BooleanField(
        default=False,
        help_text='Set five seconds after the result is entered so it cannot be changed.',
    )
    flag = models.CharField(max_length=20, choices=FLAG_CHOICES, default=FLAG_NORMAL)
    source = models.CharField(
        max_length=20,
        choices=[
            ('manual', 'Manual'),
            ('machine', 'Machine'),
        ],
        default='manual',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['report', 'parameter'],
                name='unique_value_per_parameter',
            ),
        ]

    def __str__(self):
        return f'{self.parameter.parameter_name}: {self.value} ({self.flag})'


class InstrumentResultBatch(models.Model):
    """Audit log for analyzer / machine result ingestion."""

    STATUS_APPLIED = 'applied'
    STATUS_PARTIAL = 'partial'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_APPLIED, 'Applied'),
        (STATUS_PARTIAL, 'Partial'),
        (STATUS_FAILED, 'Failed'),
    ]

    barcode = models.CharField(max_length=100, db_index=True)
    instrument_id = models.CharField(max_length=100, blank=True)
    registration = models.ForeignKey(
        Registration,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='instrument_batches',
    )
    raw_payload = models.JSONField(default=dict, blank=True)
    matched_count = models.PositiveIntegerField(default=0)
    unmatched_codes = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_FAILED)
    message = models.CharField(max_length=500, blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='instrument_batches'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Instrument batch {self.barcode} ({self.status})'


class MembershipType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    duration_months = models.PositiveIntegerField(default=12)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Membership(models.Model):
    patient_name = models.CharField(max_length=200)
    membership_type = models.ForeignKey(
        MembershipType, on_delete=models.PROTECT, related_name='memberships'
    )
    profile_image = models.ImageField(upload_to='memberships/', blank=True, null=True)
    membership_validation = models.CharField(max_length=100)
    membership_number = models.CharField(max_length=50, unique=True, blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='memberships_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient_name} - {self.membership_type.name}'

    def save(self, *args, **kwargs):
        if not self.membership_number:
            last = Membership.objects.order_by('-id').first()
            next_num = (last.id if last else 0) + 1
            self.membership_number = f'MEM{timezone.now().strftime("%Y%m")}{next_num:04d}'
        super().save(*args, **kwargs)


class CollectionCenter(models.Model):
    TYPE_INTERNAL = 'internal'
    TYPE_EXTERNAL = 'external'
    TYPE_CHOICES = [
        (TYPE_INTERNAL, 'Internal'),
        (TYPE_EXTERNAL, 'External'),
    ]

    PARTY_CASH = 'cash_party'
    PARTY_CREDIT = 'credit_party'
    PARTY_CHOICES = [
        (PARTY_CASH, 'Cash Party'),
        (PARTY_CREDIT, 'Credit Party'),
    ]

    FREQ_DAILY = 'daily'
    FREQ_MONTHLY = 'monthly'
    FREQ_YEARLY = 'yearly'
    FREQ_CHOICES = [
        (FREQ_DAILY, 'Daily'),
        (FREQ_MONTHLY, 'Monthly'),
        (FREQ_YEARLY, 'Yearly'),
    ]

    BILLING_PREPAID = 'prepaid'
    BILLING_POSTPAID = 'postpaid'
    BILLING_NONE = 'none'
    BILLING_CHOICES = [
        (BILLING_PREPAID, 'IsPrepaid'),
        (BILLING_POSTPAID, 'IsPostpaid'),
        (BILLING_NONE, 'None'),
    ]

    name = models.CharField(max_length=200, unique=True)
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='collection_centers',
    )
    center_type = models.CharField(max_length=20, choices=TYPE_CHOICES, blank=True)
    party_type = models.CharField(max_length=20, choices=PARTY_CHOICES, blank=True)
    is_default = models.BooleanField(default=False)
    has_result_sms = models.BooleanField(default=False)
    report_print_exception = models.BooleanField(default=False)
    comment = models.TextField(blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address_line1 = models.CharField(max_length=200, blank=True)
    address_line2 = models.CharField(max_length=200, blank=True)
    address_line3 = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    area = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    voucher_type = models.CharField(max_length=100, blank=True)
    ledger_name = models.CharField(max_length=200, blank=True)
    labcode_short_name = models.CharField(max_length=50, blank=True)
    labcode = models.CharField(max_length=50, blank=True)
    labcode_start = models.CharField(max_length=50, blank=True)
    frequency = models.CharField(max_length=20, choices=FREQ_CHOICES, blank=True)
    auto_increment = models.BooleanField(default=False)
    rate_master = models.CharField(max_length=100, blank=True)
    credit_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    invoice_payment_period_days = models.PositiveIntegerField(default=0)
    billing_type = models.CharField(max_length=20, choices=BILLING_CHOICES, blank=True, default=BILLING_NONE)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Area(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Areas'

    def __str__(self):
        return self.name


class RateMaster(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Rate masters'

    def __str__(self):
        return self.name


class CollectionCenterBoy(models.Model):
    GENDER_MALE = 'male'
    GENDER_FEMALE = 'female'
    GENDER_OTHER = 'other'
    GENDER_CHOICES = [
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
        (GENDER_OTHER, 'Other'),
    ]

    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    short_name = models.CharField(max_length=50, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    email = models.EmailField(blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    collection_center = models.ForeignKey(
        CollectionCenter, on_delete=models.PROTECT, related_name='boys'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['first_name', 'last_name']
        verbose_name_plural = 'Collection center boys'

    def __str__(self):
        return self.short_name or f'{self.first_name} {self.last_name}'.strip()


class DiscountReason(models.Model):
    reason = models.CharField(max_length=200)
    comment = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['reason']

    def __str__(self):
        return self.reason


class DiscountAuthority(models.Model):
    authorization_name = models.CharField(max_length=200)
    authorized_user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='discount_authorities'
    )
    mobile = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['authorization_name']
        verbose_name_plural = 'Discount authorities'

    def __str__(self):
        return self.authorization_name


class WhatsAppMessageLog(models.Model):
    STATUS_SENT = 'Sent'
    STATUS_FAILED = 'Failed'
    STATUS_PENDING = 'Pending'
    STATUS_CHOICES = [
        (STATUS_SENT, 'Sent'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_PENDING, 'Pending'),
    ]

    message_date = models.DateTimeField(auto_now_add=True)
    registration = models.ForeignKey(
        Registration, on_delete=models.SET_NULL, null=True, blank=True, related_name='whatsapp_logs'
    )
    lab_code = models.CharField(max_length=50)
    patient_name = models.CharField(max_length=200)
    mobile_no = models.CharField(max_length=20)
    referred_by = models.CharField(max_length=200, blank=True)
    sent_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='whatsapp_logs'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SENT)
    message_text = models.TextField(blank=True)

    class Meta:
        ordering = ['-message_date']
        verbose_name = 'WhatsApp message log'

    def __str__(self):
        return f'{self.lab_code} - {self.mobile_no}'


class ExpenseType(models.Model):
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Expense type'

    def __str__(self):
        return self.name


class Affiliation(models.Model):
    name = models.CharField(max_length=200, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Affiliations'

    def __str__(self):
        return self.name


class SalesReference(models.Model):
    name = models.CharField(max_length=200, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Sales references'

    def __str__(self):
        return self.name


class Doctor(models.Model):
    GENDER_MALE = 'male'
    GENDER_FEMALE = 'female'
    GENDER_CHOICES = [
        (GENDER_MALE, 'Male'),
        (GENDER_FEMALE, 'Female'),
    ]

    CONTACT_OFFICE = 'office'
    CONTACT_MOBILE = 'mobile'
    CONTACT_RESIDENCE = 'residence'
    DEFAULT_CONTACT_CHOICES = [
        (CONTACT_OFFICE, 'Office'),
        (CONTACT_MOBILE, 'Mobile'),
        (CONTACT_RESIDENCE, 'Residence'),
    ]

    ADDRESS_OFFICE = 'office'
    ADDRESS_RESIDENCE = 'residence'
    ADDRESS_TYPE_CHOICES = [
        (ADDRESS_OFFICE, 'Office'),
        (ADDRESS_RESIDENCE, 'Residence'),
    ]

    registration_number = models.CharField(max_length=50, unique=True)
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='doctors',
    )
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=50, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    date_of_birth = models.CharField(max_length=20, blank=True)
    specialization = models.CharField(max_length=200, blank=True)
    telephone_office = models.CharField(max_length=30, blank=True)
    telephone_residence = models.CharField(max_length=30, blank=True)
    mobile = models.CharField(max_length=20)
    default_contact = models.CharField(
        max_length=20, choices=DEFAULT_CONTACT_CHOICES, default=CONTACT_OFFICE, blank=True
    )
    email = models.EmailField()
    alternate_email = models.EmailField(blank=True)
    address_line1 = models.CharField(max_length=200)
    address_line2 = models.CharField(max_length=200, blank=True)
    address_line3 = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    address_type = models.CharField(
        max_length=20, choices=ADDRESS_TYPE_CHOICES, default=ADDRESS_OFFICE, blank=True
    )
    is_default_address = models.BooleanField(default=False)
    affiliation = models.CharField(max_length=200, blank=True)
    sales_reference = models.CharField(max_length=200, blank=True)
    commission_applicable = models.BooleanField(default=False)
    is_postpaid = models.BooleanField(default=False)
    invoice_payment_period_days = models.PositiveIntegerField(default=0)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    communication_language = models.CharField(max_length=100, blank=True)
    comment = models.TextField(blank=True)
    report_print_exception = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['first_name', 'last_name']

    def __str__(self):
        return self.short_name or self.full_name

    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return ' '.join(part for part in parts if part).strip()


class LabConfiguration(models.Model):
    FREQ_DAILY = 'daily'
    FREQ_MONTHLY = 'monthly'
    FREQ_YEARLY = 'yearly'
    FREQ_CHOICES = [
        (FREQ_DAILY, 'Daily'),
        (FREQ_MONTHLY, 'Monthly'),
        (FREQ_YEARLY, 'Yearly'),
    ]

    sms_to_patient = models.BooleanField(default=False)
    sms_to_doctor = models.BooleanField(default=False)
    sms_to_lab = models.BooleanField(default=False)
    sms_to_lab_mobile = models.CharField(max_length=30, blank=True)
    sms_to_other = models.BooleanField(default=False)
    sms_to_other_mobile = models.CharField(max_length=30, blank=True)
    sms_to_pathologist_appointment = models.BooleanField(default=False)
    sms_to_pathologist_mobile = models.CharField(max_length=30, blank=True)
    sms_to_collection_center = models.BooleanField(default=False)
    sms_to_affiliation = models.BooleanField(default=False)

    email_to_patient = models.BooleanField(default=True)
    email_to_doctor = models.BooleanField(default=True)
    email_to_lab = models.BooleanField(default=True)
    email_to_lab_address = models.EmailField(blank=True)
    email_to_collection_center = models.BooleanField(default=True)
    email_to_affiliation = models.BooleanField(default=False)

    whatsapp_to_patient = models.BooleanField(default=True)
    whatsapp_to_doctor = models.BooleanField(default=False)
    whatsapp_to_affiliation = models.BooleanField(default=False)
    whatsapp_to_autorelease = models.BooleanField(default=False)

    lab_code_prefix = models.CharField(max_length=20, default='1')
    lab_code_start = models.CharField(max_length=20, default='69')
    lab_code_frequency = models.CharField(max_length=20, choices=FREQ_CHOICES, default=FREQ_DAILY)
    lab_code_auto_increment = models.BooleanField(default=True)
    next_patient_sequence = models.PositiveIntegerField(
        default=0,
        help_text='Last allocated numeric patient ID; 0 means backfill from patients on first use.',
    )

    report_show_header = models.BooleanField(default=True)
    report_show_footer = models.BooleanField(default=True)
    allow_print_without_approve = models.BooleanField(default=False)
    reprint_report_roles = models.CharField(max_length=200, default='Admin,Pathologis')
    test_auto_approval = models.BooleanField(default=False)
    auto_registration_transfer = models.BooleanField(default=False)

    mera_batuva_token_id = models.CharField(max_length=200, blank=True)
    mera_batuva_instance_id = models.CharField(max_length=200, blank=True)
    lab_qr_code = models.ImageField(upload_to='lab_qr/', blank=True, null=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Lab configuration'

    def __str__(self):
        return 'Lab Configuration'

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ServiceAreaPincode(models.Model):
    pincode = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['pincode']
        verbose_name = 'Service area pincode'

    def __str__(self):
        return self.pincode


class LabActivity(models.Model):
    TYPE_DAILY = 'daily'
    TYPE_WEEKLY = 'weekly'
    TYPE_MONTHLY = 'monthly'
    TYPE_ONE_TIME = 'one_time'
    TYPE_CHOICES = [
        (TYPE_DAILY, 'Daily'),
        (TYPE_WEEKLY, 'Weekly'),
        (TYPE_MONTHLY, 'Monthly'),
        (TYPE_ONE_TIME, 'One Time'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    creation_date = models.CharField(max_length=20)
    activity_date = models.DateField(null=True, blank=True)
    activity_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_DAILY)
    eta = models.CharField(max_length=100, blank=True)
    remark = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='activities'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-activity_date', '-created_at']
        verbose_name_plural = 'Lab activities'

    def __str__(self):
        return self.title

    @staticmethod
    def parse_creation_date(value):
        from datetime import datetime
        text = (value or '').strip()
        for fmt in ('%d/%m/%Y', '%d-%m-%Y'):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
        return None

    def save(self, *args, **kwargs):
        parsed = self.parse_creation_date(self.creation_date)
        if parsed:
            self.activity_date = parsed
        super().save(*args, **kwargs)


class JoinRequest(models.Model):
    """Public 'Come N Join With Clasmo' enquiries from the landing page."""

    TYPE_FRANCHISE = 'franchise'
    TYPE_JOB = 'job'
    REQUEST_TYPE_CHOICES = [
        (TYPE_FRANCHISE, 'Franchise'),
        (TYPE_JOB, 'Job Vacancy'),
    ]

    PARTNERSHIP_BRAND = 'brand'
    PARTNERSHIP_SELF = 'self'
    PARTNERSHIP_CHOICES = [
        (PARTNERSHIP_BRAND, 'Brand'),
        (PARTNERSHIP_SELF, 'Self'),
    ]

    EXPERIENCE_FRESHER = 'fresher'
    EXPERIENCE_EXPERIENCED = 'experienced'
    EXPERIENCE_CHOICES = [
        (EXPERIENCE_FRESHER, 'Fresher'),
        (EXPERIENCE_EXPERIENCED, 'Experienced'),
    ]

    request_type = models.CharField(max_length=20, choices=REQUEST_TYPE_CHOICES, blank=True)
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    organization = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)

    partnership_type = models.CharField(max_length=10, choices=PARTNERSHIP_CHOICES, blank=True)
    contact_person = models.CharField(max_length=150, blank=True)
    full_address = models.TextField(blank=True)
    pincode = models.CharField(max_length=12, blank=True)
    proof_of_address = models.CharField(max_length=200, blank=True)
    letterhead_photo = models.FileField(upload_to='join/franchise/', blank=True, null=True)
    lab_interior_photo = models.FileField(upload_to='join/franchise/', blank=True, null=True)

    branch = models.CharField(max_length=100, blank=True)
    experience_type = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, blank=True)
    current_employer = models.CharField(max_length=200, blank=True)
    total_experience = models.CharField(max_length=50, blank=True)
    last_salary = models.CharField(max_length=50, blank=True)
    resume = models.FileField(upload_to='join/job/', blank=True, null=True)

    is_handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Join request'

    def __str__(self):
        label = self.get_request_type_display() if self.request_type else 'Enquiry'
        return f'{label}: {self.name} ({self.phone or "-"})'


class SelfPatientQuery(models.Model):
    """Public patient query from Test Quorum with photo upload."""

    test_name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='patient-queries/')
    is_handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Self patient query'
        verbose_name_plural = 'Self patient queries'

    def __str__(self):
        return f'{self.test_name} ({self.created_at:%d-%b-%Y})'


class FranchiseCommissionConfig(models.Model):
    """
    Default hierarchical commission rates (% of registration net_amount).
    Used as fallback when a zone has no ZoneFranchiseRate row.
    """

    sub_franchise_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=5,
        help_text='Commission % credited to Sub-Franchise when they (or their booking) generate revenue.',
    )
    franchisee_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=3,
        help_text='Commission % credited to Prime in the hierarchy.',
    )
    super_franchisee_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=2,
        help_text='Commission % credited to Supreme in the hierarchy.',
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Franchise commission config'

    def __str__(self):
        return (
            f'Commission Sub {self.sub_franchise_pct}% / '
            f'Prime {self.franchisee_pct}% / Supreme {self.super_franchisee_pct}%'
        )

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ZoneFranchiseRate(models.Model):
    """
    Per-zone pricing + commission rates for Supreme / Prime / Sub-Franchise.
    Pricing % is the share of MRP charged to that role when booking.
    Commission % is credited to that role from registration net_amount.
    """

    zone = models.OneToOneField(Zone, on_delete=models.CASCADE, related_name='franchise_rate')

    super_franchisee_price_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=100,
        help_text='% of MRP charged to Supreme when booking.',
    )
    franchisee_price_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=100,
        help_text='% of MRP charged to Prime when booking.',
    )
    sub_franchise_price_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=100,
        help_text='% of MRP charged to Sub-Franchise when booking.',
    )

    super_franchisee_commission_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=2,
        help_text='Commission % credited to Supreme.',
    )
    franchisee_commission_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=3,
        help_text='Commission % credited to Prime.',
    )
    sub_franchise_commission_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=5,
        help_text='Commission % credited to Sub-Franchise.',
    )

    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_zone_franchise_rates',
    )

    class Meta:
        ordering = ['zone__sort_order', 'zone_id']
        verbose_name = 'Zone franchise rate'

    def __str__(self):
        return f'{self.zone.name} franchise rates'

    @classmethod
    def ensure_for_zone(cls, zone, *, defaults_from_solo=True):
        if not zone:
            return None
        existing = cls.objects.filter(zone=zone).first()
        if existing:
            return existing
        defaults = {
            'super_franchisee_price_pct': 100,
            'franchisee_price_pct': 100,
            'sub_franchise_price_pct': 100,
            'super_franchisee_commission_pct': 2,
            'franchisee_commission_pct': 3,
            'sub_franchise_commission_pct': 5,
            'is_active': True,
        }
        if defaults_from_solo:
            solo = FranchiseCommissionConfig.get_solo()
            defaults.update({
                'super_franchisee_commission_pct': solo.super_franchisee_pct,
                'franchisee_commission_pct': solo.franchisee_pct,
                'sub_franchise_commission_pct': solo.sub_franchise_pct,
                'is_active': solo.is_active,
            })
        return cls.objects.create(zone=zone, **defaults)


class FranchisePricingOverride(models.Model):
    """
    Multi-level pricing set by Supreme (for Prime) or Prime (for Sub-Franchise).
    Overrides the admin ZoneFranchiseRate defaults for downstream roles.
    """

    TARGET_FRANCHISEE = User.ROLE_FRANCHISEE
    TARGET_SUB_FRANCHISE = User.ROLE_SUB_FRANCHISE
    TARGET_ROLE_CHOICES = [
        (TARGET_FRANCHISEE, 'Prime (Franchise)'),
        (TARGET_SUB_FRANCHISE, 'Sub-Franchise'),
    ]

    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='pricing_overrides')
    set_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='pricing_overrides_set',
        help_text='Supreme sets Prime rates; Prime sets Sub-Franchise rates.',
    )
    target_role = models.CharField(max_length=30, choices=TARGET_ROLE_CHOICES)
    price_pct_of_mrp = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100,
        help_text='% of catalog MRP charged to the downstream role.',
    )
    commission_pct = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Optional commission override for the target role.',
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['zone__sort_order', 'set_by_id', 'target_role']
        constraints = [
            models.UniqueConstraint(
                fields=['zone', 'set_by', 'target_role'],
                name='unique_pricing_override_per_setter',
            ),
        ]

    def __str__(self):
        return f'{self.zone.name}: {self.set_by.username} → {self.target_role}'


class FranchiseTestRate(models.Model):
    """
    Per-test markup (%) on Franchisee Price for a franchise account (typically Supreme).
    Assigned / final price = Franchisee Price × (1 + rate_pct / 100).
    """

    franchise_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='test_rates',
        help_text='Franchise account this rate applies to (usually Supreme).',
    )
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='franchise_rates')
    rate_pct = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        help_text='% increase on Franchisee Price for this test.',
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='franchise_test_rates_updated',
    )

    class Meta:
        ordering = ['test__name', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['franchise_user', 'test'],
                name='unique_franchise_test_rate',
            ),
        ]

    def __str__(self):
        return f'{self.franchise_user.username} / {self.test.name}: {self.rate_pct}%'


class FranchiseWallet(models.Model):
    """Per-user wallet balance for franchise hierarchy actors."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='franchise_wallet')
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, default='INR')
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['user__username']
        verbose_name = 'Franchise wallet'

    def __str__(self):
        return f'{self.user.username}: {self.balance} {self.currency}'


class WalletTransaction(models.Model):
    """Immutable ledger entry for franchise wallet credits/debits."""

    TYPE_COMMISSION = 'commission'
    TYPE_TOP_UP = 'top_up'
    TYPE_DEBIT = 'debit'
    TYPE_ADJUSTMENT = 'adjustment'
    TYPE_DEMO = 'demo'
    TYPE_CHOICES = [
        (TYPE_COMMISSION, 'Commission'),
        (TYPE_TOP_UP, 'Top-up'),
        (TYPE_DEBIT, 'Debit'),
        (TYPE_ADJUSTMENT, 'Adjustment'),
        (TYPE_DEMO, 'Demo'),
    ]

    DIR_CREDIT = 'credit'
    DIR_DEBIT = 'debit'
    DIR_CHOICES = [
        (DIR_CREDIT, 'Credit'),
        (DIR_DEBIT, 'Debit'),
    ]

    wallet = models.ForeignKey(FranchiseWallet, on_delete=models.CASCADE, related_name='transactions')
    txn_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    direction = models.CharField(max_length=10, choices=DIR_CHOICES, default=DIR_CREDIT)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2)
    commission_rate_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    base_amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        help_text='Registration net_amount (or demo base) used to compute commission.',
    )
    beneficiary_role = models.CharField(max_length=30, blank=True)
    batch_key = models.CharField(max_length=64, blank=True, db_index=True)
    description = models.CharField(max_length=255, blank=True)
    registration = models.ForeignKey(
        Registration,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wallet_transactions',
    )
    source_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wallet_transactions_sourced',
        help_text='User whose booking/activity generated this credit.',
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wallet_transactions_created',
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['txn_type', 'created_at']),
            models.Index(fields=['batch_key']),
        ]

    def __str__(self):
        sign = '+' if self.direction == self.DIR_CREDIT else '-'
        return f'{sign}{self.amount} {self.txn_type} → {self.wallet.user_id}'


class FranchiseLedgerEvent(models.Model):
    """Investment / accounting events for franchise Track Ledger."""

    TYPE_ENTRY = 'entry'
    TYPE_TEST_ADDITION = 'test_addition'
    TYPE_REFUND = 'refund'
    TYPE_CHOICES = [
        (TYPE_ENTRY, 'Entry'),
        (TYPE_TEST_ADDITION, 'Test Addition'),
        (TYPE_REFUND, 'Refund'),
    ]

    event_type = models.CharField(max_length=30, choices=TYPE_CHOICES, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    quantity = models.PositiveIntegerField(default=1)
    description = models.CharField(max_length=255, blank=True)
    registration = models.ForeignKey(
        Registration,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ledger_events',
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='franchise_ledger_events',
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['event_type', 'created_at']),
        ]

    def __str__(self):
        return f'{self.event_type} {self.amount} @ {self.created_at:%Y-%m-%d}'

