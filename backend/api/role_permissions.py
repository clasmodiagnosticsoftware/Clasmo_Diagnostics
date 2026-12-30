"""Lab role and per-login permission definitions."""

ALL_ROLES = (
    'super_admin',
    'admin',
    'hr',
    'pathologist',
    'technician',
    'receptionist',
    'user',
    'super_franchisee',
    'franchisee',
    'sub_franchise',
)

LAB_STAFF_ROLES = (
    'super_admin',
    'admin',
    'hr',
    'pathologist',
    'technician',
    'receptionist',
    'user',
)

PATIENT_ENTRY_ROLES = (
    'super_admin',
    'admin',
    'super_franchisee',
    'franchisee',
    'sub_franchise',
)

FRANCHISE_ROLES = (
    'super_franchisee',
    'franchisee',
    'sub_franchise',
)

ADMINISTRATION_ROLES = tuple(role for role in ALL_ROLES if role != 'receptionist')
PORTFOLIO_ROLES = ADMINISTRATION_ROLES

FEATURE_GROUPS = [
    {
        'id': 'core',
        'label': 'Core',
        'features': [
            {'key': 'dashboard', 'label': 'Dashboard'},
            {'key': 'search', 'label': 'Search'},
            {'key': 'help', 'label': 'Help'},
            {'key': 'give_feedback', 'label': 'Give Feedback'},
            {'key': 'change_password', 'label': 'Change Password'},
            {'key': 'show_price', 'label': 'Show Price'},
            {'key': 'show_mrp', 'label': 'Show MRP'},
        ],
    },
    {
        'id': 'registration',
        'label': 'Registration and samples',
        'features': [
            {'key': 'registration', 'label': 'Test Registration'},
            {'key': 'entry_section', 'label': 'Entry Section'},
            {'key': 'barcode_link', 'label': 'Link Barcode'},
            {'key': 'sample_scan', 'label': 'Sample Scan'},
            {'key': 'test_result', 'label': 'Test Result'},
            {'key': 'test_result_entry', 'label': 'Test Result Entry'},
            {'key': 'result_entry', 'label': 'Result Entry'},
            {'key': 'report_preview', 'label': 'Report Preview'},
        ],
    },
    {
        'id': 'reports',
        'label': 'Reports',
        'features': [
            {'key': 'reports', 'label': 'Reports'},
            {'key': 'all_reports', 'label': 'All Reports'},
            {'key': 'search_reports', 'label': 'Search Reports'},
        ],
    },
    {
        'id': 'notifications',
        'label': 'Notifications',
        'features': [
            {'key': 'find_barcode', 'label': 'Find Barcode'},
            {'key': 'clinical_history', 'label': 'Clinical History'},
            {'key': 'test_cancellation', 'label': 'Test Cancellation'},
            {'key': 'hold_tests', 'label': 'Hold Tests'},
            {'key': 'sample_rejection', 'label': 'Rejection'},
        ],
    },
    {
        'id': 'sample_workflow',
        'label': 'Sample workflow',
        'features': [
            {'key': 'sample_accession', 'label': 'Sample Accession'},
            {'key': 'client_all_booking', 'label': 'Client All Booking'},
            {'key': 'extra_sample', 'label': 'Extra Sample'},
            {'key': 'out_sources', 'label': 'Out Sources'},
            {'key': 'out_received', 'label': 'Out Received'},
            {'key': 'sample_rack', 'label': 'Sample Rack'},
            {'key': 'sample_log', 'label': 'Sample Log'},
            {'key': 'scan_log', 'label': 'Scan Log'},
        ],
    },
    {
        'id': 'payments',
        'label': 'Payments and billing',
        'features': [
            {'key': 'online_payment', 'label': 'Online Payment'},
            {'key': 'payment_history', 'label': 'Payment History'},
            {'key': 'elab_pay', 'label': 'Elab-PAY'},
            {'key': 'make_bill', 'label': 'Make Bill'},
            {'key': 'billing_list', 'label': 'Billing List'},
            {'key': 'track_ledger', 'label': 'Track Ledger'},
            {'key': 'pricing_credits', 'label': 'Pricing and Credits'},
        ],
    },
    {
        'id': 'portfolio',
        'label': 'Test portfolio',
        'features': [
            {'key': 'test_list', 'label': 'Test List'},
            {'key': 'test_profile', 'label': 'Test Profile'},
            {'key': 'sample_report', 'label': 'Sample Report'},
            {'key': 'test_parameters', 'label': 'Test Parameter Master'},
            {'key': 'notes', 'label': 'Notes'},
            {'key': 'device_request', 'label': 'Device Request'},
        ],
    },
    {
        'id': 'administration',
        'label': 'Administration',
        'features': [
            {'key': 'administration', 'label': 'Administration'},
            {'key': 'manage_users', 'label': 'Manage Users'},
            {'key': 'manage_roles', 'label': 'Role Management'},
            {'key': 'expense_type', 'label': 'Expense Type'},
            {'key': 'user_signup', 'label': 'New User Sign Up'},
            {'key': 'my_business', 'label': 'My Business'},
            {'key': 'admin_user_lock_management', 'label': 'User Lock Management'},
            {'key': 'admin_user_management', 'label': 'User Management'},
            {'key': 'admin_membership', 'label': 'Membership'},
            {'key': 'admin_crm', 'label': 'CRM'},
            {'key': 'admin_qc_report', 'label': 'QC Report'},
            {'key': 'admin_collection_center_boy', 'label': 'Collection Center Boy'},
            {'key': 'admin_icmr_batches', 'label': 'ICMR Batches'},
            {'key': 'admin_discount_reason', 'label': 'Discount Reason'},
            {'key': 'admin_discount_authority', 'label': 'Discount Authority'},
            {'key': 'admin_whatsapp_logger', 'label': 'WhatsApp Logger'},
            {'key': 'admin_collection_center_management', 'label': 'Collection Center Management'},
            {'key': 'admin_doctor_management', 'label': 'Doctor Management'},
            {'key': 'admin_patient_management', 'label': 'Patient Management'},
            {'key': 'admin_lab_configuration', 'label': 'Lab Configuration'},
            {'key': 'admin_services_in_area', 'label': 'Services In Area'},
            {'key': 'admin_download_offline_data', 'label': 'Download Offline Data'},
            {'key': 'admin_checklist', 'label': 'CheckList'},
            {'key': 'admin_create_activity', 'label': 'Create Activity'},
            {'key': 'admin_activities', 'label': 'Activities'},
            {'key': 'admin_machine_mapping', 'label': 'Machine Mapping'},
            {'key': 'admin_area_master', 'label': 'Area Master'},
            {'key': 'admin_sales_reference_master', 'label': 'Sales Reference Master'},
            {'key': 'admin_lab_accounting', 'label': 'Lab Accounting'},
            {'key': 'admin_billing', 'label': 'Billing'},
            {'key': 'admin_rate_master', 'label': 'Rate Master'},
            {'key': 'admin_remove_test', 'label': 'Remove Test'},
            {'key': 'admin_test_details', 'label': 'Test Details'},
            {'key': 'admin_test_category', 'label': 'Test Category'},
            {'key': 'admin_upload_special_offers', 'label': 'Upload Special Offers'},
            {'key': 'admin_machine_interface', 'label': 'Machine Interface'},
            {'key': 'admin_outsource_lab', 'label': 'OutSource Lab'},
            {'key': 'admin_external_test_mapping', 'label': 'External Test Mapping'},
            {'key': 'admin_list_franchisee', 'label': 'List Franchisee'},
            {'key': 'admin_add_franchisee', 'label': 'Add Franchisee'},
            {'key': 'admin_franchise_pricing', 'label': 'Franchise Pricing'},
            {'key': 'admin_transfer_price', 'label': 'Transfer Price'},
            {'key': 'admin_franchise_credits', 'label': 'Franchise Credits'},
        ],
    },
    {
        'id': 'franchise',
        'label': 'Franchise',
        'features': [
            {'key': 'franchise_analytics', 'label': 'Analytics'},
            {'key': 'franchise_staff', 'label': 'My Staff'},
            {'key': 'franchise_prime_list', 'label': 'Prime List'},
            {'key': 'franchise_create_prime', 'label': 'Create Prime'},
            {'key': 'franchise_prime_credits', 'label': 'Prime Credits'},
            {'key': 'franchise_sub_list', 'label': 'Sub List'},
            {'key': 'franchise_create_sub', 'label': 'Create Sub'},
            {'key': 'franchise_prime_pricing', 'label': 'Prime Pricing'},
            {'key': 'franchise_sub_pricing', 'label': 'Sub Pricing'},
            {'key': 'franchise_sub_credits', 'label': 'Sub Credits'},
            {'key': 'franchise_update_profile', 'label': 'Update Profile'},
        ],
    },
]

ROLE_PERMISSION_SCHEMA = [
    {'key': feature['key'], 'label': feature['label'], 'group': group['id'], 'group_label': group['label']}
    for group in FEATURE_GROUPS
    for feature in group['features']
]

ALL_PERMISSION_KEYS = [item['key'] for item in ROLE_PERMISSION_SCHEMA]

# Roles that could open Expense Type before the dedicated permission existed.
EXPENSE_TYPE_DEFAULT_ROLES = {
    'super_admin',
    'admin',
    'hr',
    'user',
    'technician',
}

NOTES_DEFAULT_ROLES = {
    'super_admin',
    'admin',
    'hr',
    'user',
    'technician',
}

TEST_PROFILE_DEFAULT_ROLES = {
    'super_admin',
    'admin',
    'hr',
    'user',
    'technician',
    'pathologist',
    'super_franchisee',
    'franchisee',
    'sub_franchise',
}

ENTRY_SECTION_DEFAULT_ROLES = {
    'super_admin',
    'admin',
    'super_franchisee',
    'franchisee',
    'sub_franchise',
}

PRICE_ALWAYS_VISIBLE_ROLES = {'admin', 'super_admin'}

ADMIN_MODULE_KEYS = [
    item['key'] for item in ROLE_PERMISSION_SCHEMA if item['key'].startswith('admin_')
]


FEATURE_DEFAULT_ROLES = {
    'dashboard': set(ALL_ROLES),
    'search': set(PATIENT_ENTRY_ROLES),
    'help': set(ALL_ROLES),
    'give_feedback': set(ALL_ROLES) - {'pathologist'},
    'change_password': set(ALL_ROLES),
    'show_price': set(ALL_ROLES) - set(FRANCHISE_ROLES),
    'show_mrp': set(ALL_ROLES) - set(FRANCHISE_ROLES),
    'registration': {
        'super_admin', 'admin', 'user', 'technician', 'receptionist',
        'super_franchisee', 'franchisee', 'sub_franchise',
    },
    'entry_section': set(ENTRY_SECTION_DEFAULT_ROLES),
    'barcode_link': set(PATIENT_ENTRY_ROLES),
    'sample_scan': {'super_admin', 'admin', 'technician', 'pathologist', 'receptionist', 'hr'},
    'test_result': set(PATIENT_ENTRY_ROLES) | {'technician'},
    'test_result_entry': {'super_admin', 'admin', 'technician', 'pathologist'},
    'result_entry': {'super_admin', 'admin', 'technician', 'pathologist'},
    'report_preview': set(ALL_ROLES),
    'reports': set(PATIENT_ENTRY_ROLES) | {'technician'},
    'all_reports': set(PATIENT_ENTRY_ROLES) | {'technician'},
    'search_reports': set(PATIENT_ENTRY_ROLES) | {'technician'},
    'find_barcode': set(PATIENT_ENTRY_ROLES),
    'clinical_history': set(PATIENT_ENTRY_ROLES) | {'technician'},
    'test_cancellation': set(ALL_ROLES) - {'pathologist'},
    'hold_tests': set(ALL_ROLES),
    'sample_rejection': set(ALL_ROLES) - {'receptionist'},
    'sample_accession': {'receptionist', 'technician'},
    'client_all_booking': {'technician'},
    'extra_sample': {'receptionist', 'technician'},
    'out_sources': {'receptionist', 'technician'},
    'out_received': {'receptionist', 'technician'},
    'sample_rack': {'receptionist', 'technician'},
    'sample_log': {'receptionist', 'technician'},
    'scan_log': {'receptionist', 'technician'},
    'online_payment': {'super_admin', 'admin', *FRANCHISE_ROLES},
    'payment_history': {'super_admin', 'admin', *FRANCHISE_ROLES},
    'elab_pay': set(ALL_ROLES),
    'make_bill': set(FRANCHISE_ROLES),
    'billing_list': set(FRANCHISE_ROLES),
    'track_ledger': set(FRANCHISE_ROLES),
    'pricing_credits': set(FRANCHISE_ROLES),
    'test_list': set(PORTFOLIO_ROLES),
    'test_profile': set(TEST_PROFILE_DEFAULT_ROLES),
    'sample_report': set(PORTFOLIO_ROLES),
    'test_parameters': {'super_admin', 'admin', 'pathologist'},
    'notes': set(NOTES_DEFAULT_ROLES),
    'device_request': set(ALL_ROLES) - {'pathologist'},
    'administration': set(ADMINISTRATION_ROLES),
    'manage_users': {'super_admin', 'admin', 'hr', 'super_franchisee', 'franchisee'},
    'manage_roles': {'super_admin'},
    'expense_type': set(EXPENSE_TYPE_DEFAULT_ROLES),
    'user_signup': {'super_admin', 'admin', 'hr', 'super_franchisee', 'franchisee'},
    'my_business': {'super_admin'},
    'franchise_analytics': {'super_franchisee', 'franchisee'},
    'franchise_staff': set(FRANCHISE_ROLES),
    'franchise_prime_list': {'super_franchisee'},
    'franchise_create_prime': {'super_franchisee'},
    'franchise_prime_credits': {'super_franchisee'},
    'franchise_sub_list': {'super_franchisee', 'franchisee'},
    'franchise_create_sub': {'franchisee'},
    'franchise_prime_pricing': {'super_franchisee'},
    'franchise_sub_pricing': {'franchisee'},
    'franchise_sub_credits': {'super_franchisee', 'franchisee'},
    'franchise_update_profile': set(FRANCHISE_ROLES),
}

for _admin_key in ADMIN_MODULE_KEYS:
    FEATURE_DEFAULT_ROLES[_admin_key] = {'super_admin', 'admin'}

FEATURE_DEFAULT_ROLES['admin_franchise_credits'] = set(PATIENT_ENTRY_ROLES)
FEATURE_DEFAULT_ROLES['admin_list_franchisee'] = {'super_admin', 'admin'}
FEATURE_DEFAULT_ROLES['admin_add_franchisee'] = {'super_admin', 'admin'}
FEATURE_DEFAULT_ROLES['admin_franchise_pricing'] = {'super_admin', 'admin'}
FEATURE_DEFAULT_ROLES['admin_transfer_price'] = {'super_admin', 'admin'}


def all_permissions_enabled():
    return {key: True for key in ALL_PERMISSION_KEYS}


def default_permissions_for_role(role_code):
    if role_code == 'super_admin':
        return all_permissions_enabled()
    enabled = {
        key: role_code in FEATURE_DEFAULT_ROLES.get(key, set())
        for key in ALL_PERMISSION_KEYS
    }
    if role_code == 'admin':
        enabled['show_price'] = True
        enabled['show_mrp'] = True
        enabled['manage_roles'] = False
        enabled['my_business'] = False
        for key in ADMIN_MODULE_KEYS:
            enabled[key] = True
        enabled['administration'] = True
        enabled['manage_users'] = True
    return enabled


def build_permissions(**enabled):
    return {key: bool(enabled.get(key, False)) for key in ALL_PERMISSION_KEYS}


def role_shows_amount(role_code: str, permissions: dict | None, key: str) -> bool:
    if role_code in PRICE_ALWAYS_VISIBLE_ROLES:
        return True
    stored = permissions or {}
    if key in stored:
        return bool(stored.get(key))
    return bool(stored.get('show_price_mrp'))


def role_has_entry_section(role_code: str, permissions: dict | None) -> bool:
    stored = permissions or {}
    if stored.get('entry_section') or stored.get('registration'):
        return True
    if 'entry_section' in stored or 'registration' in stored:
        return False
    return role_code in ENTRY_SECTION_DEFAULT_ROLES


def role_has_expense_type(role_code: str, permissions: dict | None) -> bool:
    stored = permissions or {}
    if 'expense_type' in stored:
        return bool(stored.get('expense_type'))
    return role_code in EXPENSE_TYPE_DEFAULT_ROLES


def role_has_notes(role_code: str, permissions: dict | None) -> bool:
    stored = permissions or {}
    if 'notes' in stored:
        return bool(stored.get('notes'))
    return role_code in NOTES_DEFAULT_ROLES


def role_has_test_profile(role_code: str, permissions: dict | None) -> bool:
    stored = permissions or {}
    if 'test_profile' in stored:
        return bool(stored.get('test_profile'))
    return role_code in TEST_PROFILE_DEFAULT_ROLES


def normalize_permissions(permissions: dict | None, role_code: str | None = None) -> dict:
    stored = permissions or {}
    defaults = default_permissions_for_role(role_code) if role_code else {}
    normalized = {}
    for key in ALL_PERMISSION_KEYS:
        if key in stored:
            normalized[key] = bool(stored.get(key))
        elif role_code:
            normalized[key] = bool(defaults.get(key, False))
        else:
            normalized[key] = False
    return normalized


def merge_role_permissions(role_code: str, stored: dict | None) -> dict:
    """Keep saved ticks and fill any feature added after the role was saved."""
    current = dict(stored or {})
    defaults = default_permissions_for_role(role_code)
    for key in ALL_PERMISSION_KEYS:
        if key not in current:
            if key == 'entry_section':
                current[key] = role_has_entry_section(role_code, current)
            elif key == 'expense_type':
                current[key] = role_has_expense_type(role_code, current)
            elif key == 'notes':
                current[key] = role_has_notes(role_code, current)
            elif key == 'test_profile':
                current[key] = role_has_test_profile(role_code, current)
            elif key in {'show_price', 'show_mrp'}:
                current[key] = role_shows_amount(role_code, current, key) if current else defaults[key]
            else:
                current[key] = defaults[key]
    if role_code in PRICE_ALWAYS_VISIBLE_ROLES:
        current['show_price'] = True
        current['show_mrp'] = True
    if role_code == 'super_admin':
        return all_permissions_enabled()
    if role_code == 'admin':
        current['manage_roles'] = False
        current['my_business'] = False
    if current.get('registration'):
        current['entry_section'] = True
    return {key: bool(current.get(key)) for key in ALL_PERMISSION_KEYS}


def effective_permissions_for_user(user, role_permissions: dict | None = None) -> dict:
    if not user:
        return {key: False for key in ALL_PERMISSION_KEYS}
    role_code = getattr(user, 'role', '') or ''
    if getattr(user, 'is_superuser', False) or role_code == 'super_admin':
        return all_permissions_enabled()
    base = merge_role_permissions(role_code, role_permissions)
    if getattr(user, 'permissions_customized', False):
        custom = normalize_permissions(getattr(user, 'permissions', None), role_code)
        # Custom map is complete after normalize with role fallback for missing keys.
        stored = getattr(user, 'permissions', None) or {}
        for key in ALL_PERMISSION_KEYS:
            if key in stored:
                base[key] = bool(stored.get(key))
            else:
                base[key] = custom[key]
    if role_code in PRICE_ALWAYS_VISIBLE_ROLES:
        base['show_price'] = True
        base['show_mrp'] = True
    base['manage_roles'] = False
    base['my_business'] = role_code == 'super_admin'
    return base


def user_has_feature(user, key: str, role_permissions: dict | None = None) -> bool:
    if not user or not key:
        return False
    if getattr(user, 'is_superuser', False) or getattr(user, 'role', '') == 'super_admin':
        return True
    return bool(effective_permissions_for_user(user, role_permissions).get(key))


DEFAULT_ROLE_DEFINITIONS = [
    {
        'code': 'admin',
        'name': 'Admin',
        'description': 'Full access to all lab modules and administration.',
        'permissions': default_permissions_for_role('admin'),
    },
    {
        'code': 'super_admin',
        'name': 'Super Admin',
        'description': 'Full access, including Price and MRP visibility for every module.',
        'permissions': default_permissions_for_role('super_admin'),
    },
    {
        'code': 'user',
        'name': 'User',
        'description': 'Front-desk and registration workflows.',
        'permissions': default_permissions_for_role('user'),
    },
    {
        'code': 'technician',
        'name': 'Technician',
        'description': 'Sample processing and result entry.',
        'permissions': default_permissions_for_role('technician'),
    },
    {
        'code': 'pathologist',
        'name': 'Pathologist',
        'description': 'Report review, authorization, and verification.',
        'permissions': default_permissions_for_role('pathologist'),
    },
    {
        'code': 'hr',
        'name': 'HR',
        'description': 'Human resources, enquiries, and staff administration.',
        'permissions': default_permissions_for_role('hr'),
    },
    {
        'code': 'receptionist',
        'name': 'Receptionist',
        'description': 'Front desk, patient registration, and search.',
        'permissions': default_permissions_for_role('receptionist'),
    },
    {
        'code': 'super_franchisee',
        'name': 'Supreme',
        'description': 'Top-level franchise owner who manages Prime accounts.',
        'permissions': default_permissions_for_role('super_franchisee'),
    },
    {
        'code': 'franchisee',
        'name': 'Prime',
        'description': 'Prime managed by a Supreme; can oversee Sub-Franchise accounts.',
        'permissions': default_permissions_for_role('franchisee'),
    },
    {
        'code': 'sub_franchise',
        'name': 'Sub-Franchise',
        'description': 'Sub-franchise unit managed by a Prime supervisor.',
        'permissions': default_permissions_for_role('sub_franchise'),
    },
]
