export const FEATURE_GROUPS = [
  {
    id: 'core',
    label: 'Core',
    features: [
      { key: 'dashboard', label: 'Dashboard' },
      { key: 'search', label: 'Search' },
      { key: 'help', label: 'Help' },
      { key: 'give_feedback', label: 'Give Feedback' },
      { key: 'change_password', label: 'Change Password' },
      { key: 'show_price', label: 'Show Price' },
      { key: 'show_mrp', label: 'Show MRP' },
    ],
  },
  {
    id: 'registration',
    label: 'Registration and samples',
    features: [
      { key: 'registration', label: 'Test Registration' },
      { key: 'entry_section', label: 'Entry Section' },
      { key: 'barcode_link', label: 'Link Barcode' },
      { key: 'sample_scan', label: 'Sample Scan' },
      { key: 'test_result', label: 'Test Result' },
      { key: 'test_result_entry', label: 'Test Result Entry' },
      { key: 'result_entry', label: 'Result Entry' },
      { key: 'report_preview', label: 'Report Preview' },
    ],
  },
  {
    id: 'reports',
    label: 'Reports',
    features: [
      { key: 'reports', label: 'Reports' },
      { key: 'all_reports', label: 'All Reports' },
      { key: 'search_reports', label: 'Search Reports' },
    ],
  },
  {
    id: 'notifications',
    label: 'Notifications',
    features: [
      { key: 'find_barcode', label: 'Find Barcode' },
      { key: 'clinical_history', label: 'Clinical History' },
      { key: 'test_cancellation', label: 'Test Cancellation' },
      { key: 'hold_tests', label: 'Hold Tests' },
      { key: 'sample_rejection', label: 'Rejection' },
    ],
  },
  {
    id: 'sample_workflow',
    label: 'Sample workflow',
    features: [
      { key: 'sample_accession', label: 'Sample Accession' },
      { key: 'client_all_booking', label: 'Client All Booking' },
      { key: 'extra_sample', label: 'Extra Sample' },
      { key: 'out_sources', label: 'Out Sources' },
      { key: 'out_received', label: 'Out Received' },
      { key: 'sample_rack', label: 'Sample Rack' },
      { key: 'sample_log', label: 'Sample Log' },
      { key: 'scan_log', label: 'Scan Log' },
    ],
  },
  {
    id: 'payments',
    label: 'Payments and billing',
    features: [
      { key: 'online_payment', label: 'Online Payment' },
      { key: 'payment_history', label: 'Payment History' },
      { key: 'elab_pay', label: 'Elab-PAY' },
      { key: 'make_bill', label: 'Make Bill' },
      { key: 'billing_list', label: 'Billing List' },
      { key: 'track_ledger', label: 'Track Ledger' },
      { key: 'pricing_credits', label: 'Pricing and Credits' },
    ],
  },
  {
    id: 'portfolio',
    label: 'Test portfolio',
    features: [
      { key: 'test_list', label: 'Test List' },
      { key: 'test_profile', label: 'Test Profile' },
      { key: 'sample_report', label: 'Sample Report' },
      { key: 'test_parameters', label: 'Test Parameter Master' },
      { key: 'notes', label: 'Notes' },
      { key: 'device_request', label: 'Device Request' },
    ],
  },
  {
    id: 'administration',
    label: 'Administration',
    features: [
      { key: 'administration', label: 'Administration' },
      { key: 'manage_users', label: 'Manage Users' },
      { key: 'manage_roles', label: 'Role Management' },
      { key: 'expense_type', label: 'Expense Type' },
      { key: 'user_signup', label: 'New User Sign Up' },
      { key: 'my_business', label: 'My Business' },
      { key: 'admin_user_lock_management', label: 'User Lock Management' },
      { key: 'admin_user_management', label: 'User Management' },
      { key: 'admin_membership', label: 'Membership' },
      { key: 'admin_crm', label: 'CRM' },
      { key: 'admin_qc_report', label: 'QC Report' },
      { key: 'admin_collection_center_boy', label: 'Collection Center Boy' },
      { key: 'admin_icmr_batches', label: 'ICMR Batches' },
      { key: 'admin_discount_reason', label: 'Discount Reason' },
      { key: 'admin_discount_authority', label: 'Discount Authority' },
      { key: 'admin_whatsapp_logger', label: 'WhatsApp Logger' },
      { key: 'admin_collection_center_management', label: 'Collection Center Management' },
      { key: 'admin_doctor_management', label: 'Doctor Management' },
      { key: 'admin_patient_management', label: 'Patient Management' },
      { key: 'admin_lab_configuration', label: 'Lab Configuration' },
      { key: 'admin_services_in_area', label: 'Services In Area' },
      { key: 'admin_download_offline_data', label: 'Download Offline Data' },
      { key: 'admin_checklist', label: 'CheckList' },
      { key: 'admin_create_activity', label: 'Create Activity' },
      { key: 'admin_activities', label: 'Activities' },
      { key: 'admin_machine_mapping', label: 'Machine Mapping' },
      { key: 'admin_area_master', label: 'Area Master' },
      { key: 'admin_sales_reference_master', label: 'Sales Reference Master' },
      { key: 'admin_lab_accounting', label: 'Lab Accounting' },
      { key: 'admin_billing', label: 'Billing' },
      { key: 'admin_rate_master', label: 'Rate Master' },
      { key: 'admin_remove_test', label: 'Remove Test' },
      { key: 'admin_test_details', label: 'Test Details' },
      { key: 'admin_test_category', label: 'Test Category' },
      { key: 'admin_upload_special_offers', label: 'Upload Special Offers' },
      { key: 'admin_machine_interface', label: 'Machine Interface' },
      { key: 'admin_outsource_lab', label: 'OutSource Lab' },
      { key: 'admin_external_test_mapping', label: 'External Test Mapping' },
      { key: 'admin_list_franchisee', label: 'List Franchisee' },
      { key: 'admin_add_franchisee', label: 'Add Franchisee' },
      { key: 'admin_franchise_pricing', label: 'Franchise Pricing' },
      { key: 'admin_transfer_price', label: 'Transfer Price' },
      { key: 'admin_franchise_credits', label: 'Franchise Credits' },
    ],
  },
  {
    id: 'franchise',
    label: 'Franchise',
    features: [
      { key: 'franchise_analytics', label: 'Analytics' },
      { key: 'franchise_staff', label: 'My Staff' },
      { key: 'franchise_prime_list', label: 'Prime List' },
      { key: 'franchise_create_prime', label: 'Create Prime' },
      { key: 'franchise_prime_credits', label: 'Prime Credits' },
      { key: 'franchise_sub_list', label: 'Sub List' },
      { key: 'franchise_create_sub', label: 'Create Sub' },
      { key: 'franchise_prime_pricing', label: 'Prime Pricing' },
      { key: 'franchise_sub_pricing', label: 'Sub Pricing' },
      { key: 'franchise_sub_credits', label: 'Sub Credits' },
      { key: 'franchise_update_profile', label: 'Update Profile' },
    ],
  },
];

export const ROLE_PERMISSION_SCHEMA = FEATURE_GROUPS.flatMap((group) => (
  group.features.map((feature) => ({
    ...feature,
    group: group.id,
    group_label: group.label,
  }))
));

export const PRICE_ALWAYS_VISIBLE_ROLES = ['admin', 'super_admin'];

export const ENTRY_SECTION_DEFAULT_ROLES = [
  'super_admin',
  'admin',
  'super_franchisee',
  'franchisee',
  'sub_franchise',
];

export const EXPENSE_TYPE_DEFAULT_ROLES = [
  'super_admin',
  'admin',
  'hr',
  'user',
  'technician',
];

export const NOTES_DEFAULT_ROLES = [
  'super_admin',
  'admin',
  'hr',
  'user',
  'technician',
];

export const TEST_PROFILE_DEFAULT_ROLES = [
  'super_admin',
  'admin',
  'hr',
  'user',
  'technician',
  'pathologist',
  'super_franchisee',
  'franchisee',
  'sub_franchise',
];

function alwaysSeesAmounts(user) {
  return user?.role === 'admin' || user?.role === 'super_admin';
}

export function isSuperAdminUser(user) {
  return user?.role === 'super_admin';
}

export function canViewPrice(user) {
  if (!user) return false;
  if (alwaysSeesAmounts(user)) return true;
  if (typeof user.permissions?.show_price === 'boolean') return user.permissions.show_price;
  if (typeof user.show_price === 'boolean') return user.show_price;
  return Boolean(user.show_price_mrp);
}

export function canViewMrp(user) {
  if (!user) return false;
  if (alwaysSeesAmounts(user)) return true;
  if (typeof user.permissions?.show_mrp === 'boolean') return user.permissions.show_mrp;
  if (typeof user.show_mrp === 'boolean') return user.show_mrp;
  return Boolean(user.show_price_mrp);
}

export function canAccessEntrySection(user) {
  if (!user) return false;
  if (isSuperAdminUser(user)) return true;
  if (typeof user.permissions?.entry_section === 'boolean') return user.permissions.entry_section;
  if (user.entry_section === true || user.registration === true) return true;
  if (user.permissions && (user.permissions.entry_section === true || user.permissions.registration === true)) {
    return true;
  }
  if (typeof user.entry_section === 'boolean') return user.entry_section;
  return ENTRY_SECTION_DEFAULT_ROLES.includes(user.role);
}

export function canAccessExpenseType(user) {
  if (!user) return false;
  if (isSuperAdminUser(user)) return true;
  if (typeof user.permissions?.expense_type === 'boolean') return user.permissions.expense_type;
  if (typeof user.expense_type === 'boolean') return user.expense_type;
  return EXPENSE_TYPE_DEFAULT_ROLES.includes(user.role);
}

export function canAccessNotes(user) {
  if (!user) return false;
  if (isSuperAdminUser(user)) return true;
  if (typeof user.permissions?.notes === 'boolean') return user.permissions.notes;
  if (typeof user.notes === 'boolean') return user.notes;
  return NOTES_DEFAULT_ROLES.includes(user.role);
}

export function canAccessTestProfile(user) {
  if (!user) return false;
  if (isSuperAdminUser(user)) return true;
  if (typeof user.permissions?.test_profile === 'boolean') return user.permissions.test_profile;
  if (typeof user.test_profile === 'boolean') return user.test_profile;
  return TEST_PROFILE_DEFAULT_ROLES.includes(user.role);
}

export function userHasPermission(user, key) {
  if (!user || !key) return false;
  if (isSuperAdminUser(user)) return true;
  if (key === 'entry_section') return canAccessEntrySection(user);
  if (key === 'expense_type') return canAccessExpenseType(user);
  if (key === 'notes') return canAccessNotes(user);
  if (key === 'test_profile') return canAccessTestProfile(user);
  if (key === 'show_price') return canViewPrice(user);
  if (key === 'show_mrp') return canViewMrp(user);
  if (user.permissions && typeof user.permissions[key] === 'boolean') {
    return user.permissions[key];
  }
  return false;
}

export function canSeeNavItem(item, user) {
  if (!item || item.action === 'logout') return true;
  const role = user?.role;
  if (role === 'super_admin') {
    if (item.excludeRoles?.includes(role)) return false;
    if (item.roles?.length && !item.roles.includes(role)) return false;
    return true;
  }
  if (item.permission) return userHasPermission(user, item.permission);
  if (item.excludeRoles?.includes(role)) return false;
  if (item.roles?.length && !item.roles.includes(role)) return false;
  return true;
}
