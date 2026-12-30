import { ROLES } from './roles';

/** Workflow modules shown only to Super Admin inside Administration. */
export const SUPER_ADMIN_WORKFLOW_COLUMNS = [
  {
    id: 'registration-sections',
    title: 'Registration Sections',
    roles: [ROLES.SUPER_ADMIN],
    links: [
      { href: '/entry/new', label: 'New Entry', permission: 'entry_section' },
      { href: '/entry/list', label: 'Edit Entry', permission: 'entry_section' },
      { href: '/entry/test-addition', label: 'Test Addition', permission: 'entry_section' },
      { href: '/reports-section/all', label: 'All Reports', permission: 'all_reports' },
      { href: '/reports-section/search', label: 'Search Reports', permission: 'search_reports' },
    ],
  },
  {
    id: 'notifications',
    title: 'Notifications',
    roles: [ROLES.SUPER_ADMIN],
    links: [
      { href: '/notifications/find-barcode', label: 'Find Barcode', permission: 'find_barcode' },
      { href: '/notifications/clinical-history', label: 'Clinical History', permission: 'clinical_history' },
      { href: '/notifications/test-cancellation', label: 'Test Cancellation', permission: 'test_cancellation' },
      { href: '/hold-tests', label: 'Hold Tests', permission: 'hold_tests' },
      { href: '/sample-rejection', label: 'Rejection', permission: 'sample_rejection' },
    ],
  },
];

/** Franchise tools in Administration for Super Admin and Admin. */
export const FRANCHISE_ADMIN_COLUMN = {
  id: 'franchise-management',
  title: 'Franchise',
  roles: [ROLES.SUPER_ADMIN, ROLES.ADMIN],
  links: [
    { href: '/admin/list-franchisee', label: 'List Franchisee', permission: 'admin_list_franchisee' },
    { href: '/admin/add-franchisee', label: 'Add Franchisee', permission: 'admin_add_franchisee' },
    { href: '/admin/franchise-bulk-pricing', label: 'Franchise Pricing', permission: 'admin_franchise_pricing' },
    { href: '/admin/franchise-transfer-pricing', label: 'Transfer Price', permission: 'admin_transfer_price' },
    {
      href: '/admin/franchise-pricing-credits',
      label: 'Franchise Credits',
      permission: 'admin_franchise_credits',
    },
  ],
};

/** Paths that keep the Administration sidebar open for Super Admin. */
export const SUPER_ADMIN_ADMIN_SHELL_PATHS = [
  '/sample-scan',
  '/entry',
  '/barcode-link',
  '/registration',
  '/reports-section',
  '/notifications/find-barcode',
  '/notifications/clinical-history',
  '/notifications/test-cancellation',
  '/hold-tests',
  '/sample-rejection',
  '/admin/list-franchisee',
  '/admin/add-franchisee',
  '/admin/franchise-bulk-pricing',
  '/admin/franchise-transfer-pricing',
  '/admin/franchise-pricing-credits',
];

export function isSuperAdminAdminShellPath(pathname = '') {
  return SUPER_ADMIN_ADMIN_SHELL_PATHS.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`),
  );
}

export const ADMIN_COLUMNS = [
  ...SUPER_ADMIN_WORKFLOW_COLUMNS,
  FRANCHISE_ADMIN_COLUMN,
  {
    id: 'user-management',
    title: 'User Management',
    links: [
      { slug: 'user-lock-management', label: 'User Lock Management', permission: 'admin_user_lock_management' },
      { slug: 'user-management', label: 'User Management', permission: 'admin_user_management' },
      {
        slug: 'role-management',
        label: 'Role Management',
        permission: 'manage_roles',
        roles: [ROLES.SUPER_ADMIN],
      },
      { slug: 'change-password', label: 'Change Password', permission: 'change_password' },
      { slug: 'membership', label: 'Membership', permission: 'admin_membership' },
      { slug: 'crm', label: 'CRM', permission: 'admin_crm' },
      { slug: 'qc-report', label: 'QC Report', permission: 'admin_qc_report' },
      { slug: 'collection-center-boy', label: 'Collection Center Boy', permission: 'admin_collection_center_boy' },
      { slug: 'icmr-batches', label: 'ICMR Batches', permission: 'admin_icmr_batches' },
      { slug: 'discount-reason', label: 'Discount Reason', permission: 'admin_discount_reason' },
      { slug: 'discount-authority', label: 'Discount Authority', permission: 'admin_discount_authority' },
      { slug: 'whatsapp-logger', label: 'WhatsApp Logger', permission: 'admin_whatsapp_logger' },
    ],
  },
  {
    id: 'lab-management',
    title: 'Lab Management',
    links: [
      { slug: 'collection-center-management', label: 'Collection Center Management', permission: 'admin_collection_center_management' },
      { slug: 'doctor-management', label: 'Doctor Management', permission: 'admin_doctor_management' },
      { slug: 'patient-management', label: 'Patient Management', permission: 'admin_patient_management' },
      { slug: 'lab-configuration', label: 'Lab Configuration', permission: 'admin_lab_configuration' },
      { slug: 'services-in-area', label: 'Services In Area', permission: 'admin_services_in_area' },
      { slug: 'download-offline-data', label: 'Download offline data', permission: 'admin_download_offline_data' },
      { slug: 'checklist', label: 'CheckList', permission: 'admin_checklist' },
      { slug: 'create-activity', label: 'Create Activity', permission: 'admin_create_activity' },
      { slug: 'activities', label: 'Activities', permission: 'admin_activities' },
      { slug: 'machine-mapping', label: 'Machine Mapping', permission: 'admin_machine_mapping' },
      { slug: 'area-master', label: 'Area Master', permission: 'admin_area_master' },
      { slug: 'sales-reference-master', label: 'Sales Reference Master', permission: 'admin_sales_reference_master' },
    ],
  },
  {
    id: 'accounting',
    title: 'Accounting',
    links: [
      { slug: 'lab-accounting', label: 'Lab Accounting', permission: 'admin_lab_accounting' },
      { slug: 'billing', label: 'Billing', permission: 'admin_billing' },
      { slug: 'rate-master', label: 'Rate Master', permission: 'admin_rate_master' },
    ],
  },
  {
    id: 'test-mgmt',
    title: 'Test Mgmt',
    links: [
      {
        slug: 'remove-test-with-parameters',
        label: 'Remove Test',
        href: '/portfolio/sample-report?edit=1',
        permission: 'admin_remove_test',
      },
      { slug: 'test-details', label: 'Test Details', permission: 'admin_test_details' },
      { slug: 'test-category', label: 'Test Category', permission: 'admin_test_category' },
      {
        slug: 'test-profile',
        label: 'Test Profile',
        href: '/portfolio/test-profile',
        permission: 'test_profile',
        excludeRoles: [ROLES.SUPER_ADMIN],
      },
      { slug: 'upload-special-offers', label: 'Upload Special Offers', permission: 'admin_upload_special_offers' },
      { slug: 'machine-interface', label: 'Machine Interface', permission: 'admin_machine_interface' },
      { slug: 'outsource-lab', label: 'OutSource Lab', permission: 'admin_outsource_lab' },
      { slug: 'external-test-mapping', label: 'External Test Mapping', permission: 'admin_external_test_mapping' },
    ],
  },
];

export function getAdminPath(slug) {
  return `/admin/${slug}`;
}

export function permissionForAdminModule(module) {
  if (module?.permission) return module.permission;
  if (module?.slug === 'role-management') return 'manage_roles';
  if (module?.slug === 'change-password') return 'change_password';
  if (module?.slug === 'test-profile') return 'test_profile';
  if (module?.slug) return `admin_${String(module.slug).replace(/-/g, '_')}`;
  return 'administration';
}

export function getAllAdminModules() {
  return ADMIN_COLUMNS.flatMap((column) =>
    column.links.map((link) => ({
      ...link,
      columnId: column.id,
      columnTitle: column.title,
      path: link.href || getAdminPath(link.slug),
    })),
  );
}
