import { STANDARD_NAV } from './nav';
import { RECEPTION_WORKFLOW_ROLES, SAMPLE_WORKFLOW_PORTAL_NAV } from './receptionNav';
import { FRANCHISE_ROLES, ROLES } from './roles';

/** Shared franchise portal sidebar for Supreme, Prime, and Sub-Franchise. */
export const FRANCHISE_NAV = [
  { id: 'dashboard', label: 'Dashboard', href: '/dashboard', icon: 'dashboard', permission: 'dashboard' },
  {
    id: 'analytics',
    label: 'Analytics',
    href: '/franchise/analytics',
    icon: 'analytics',
    permission: 'franchise_analytics',
    excludeRoles: [ROLES.SUB_FRANCHISE],
  },

  {
    section: 'BOOKING SECTIONS',
    items: [
      {
        id: 'manage-booking',
        label: 'Entry Section',
        href: '/franchise/manage-booking/new',
        icon: 'layers',
        permission: 'entry_section',
        children: [
          { label: 'New Entry', href: '/franchise/manage-booking/new' },
          { label: 'Edit Entry', href: '/franchise/manage-booking/list' },
          { label: 'Test Addition', href: '/franchise/manage-booking/test-addition' },
        ],
      },
      {
        id: 'manage-reports',
        label: 'Report Section',
        href: '/franchise/manage-reports/all',
        icon: 'layers',
        permission: 'all_reports',
        children: [
          { label: 'All Reports', href: '/franchise/manage-reports/all' },
          { label: 'Search Reports', href: '/franchise/manage-reports/search' },
        ],
      },
    ],
  },

  {
    section: 'NOTIFICATIONS',
    items: [
      {
        id: 'find-barcode',
        label: 'Find Barcode',
        href: '/franchise/find-barcode',
        icon: 'chip',
        permission: 'find_barcode',
      },
      {
        id: 'clinical-history',
        label: 'Clinical History',
        href: '/franchise/clinical-history',
        icon: 'chip',
        permission: 'clinical_history',
      },
      {
        id: 'test-cancellation',
        label: 'Test Cancellation',
        href: '/franchise/test-cancellation',
        icon: 'layers',
        permission: 'test_cancellation',
      },
      {
        id: 'hold',
        label: 'Hold Tests',
        href: '/franchise/hold',
        icon: 'chip',
        permission: 'hold_tests',
      },
      { id: 'rejection', label: 'Rejection', href: '/franchise/rejection', icon: 'layers', permission: 'sample_rejection' },
    ],
  },

  {
    section: 'PAYMENT SECTION',
    items: [
      {
        id: 'online-payment',
        label: 'Online Payment',
        href: '/franchise/online-payment',
        icon: 'payment',
        accent: true,
        permission: 'online_payment',
      },
      {
        id: 'payment-history',
        label: 'Payment History',
        href: '/franchise/payment-history',
        icon: 'layers',
        permission: 'payment_history',
      },
    ],
  },

  {
    section: 'BILL SECTION',
    items: [
      { id: 'make-bill', label: 'Make Bill', href: '/franchise/make-bill', icon: 'layers', permission: 'make_bill' },
      { id: 'billing-list', label: 'Billing List', href: '/franchise/billing-list', icon: 'layers', permission: 'billing_list' },
    ],
  },

  {
    section: 'ACCOUNTING',
    items: [
      {
        id: 'track-ledger',
        label: 'Track Ledger / Accounting',
        href: '/franchise/track-ledger',
        icon: 'analytics',
        permission: 'track_ledger',
      },
      {
        id: 'pricing-credits',
        label: 'Pricing & Credits',
        href: '/franchise/pricing-credits',
        icon: 'analytics',
        permission: 'pricing_credits',
      },
      {
        id: 'franchisee-pricing',
        label: 'Prime Pricing',
        href: '/franchise/franchisee-pricing',
        icon: 'layers',
        permission: 'franchise_prime_pricing',
        excludeRoles: [ROLES.FRANCHISEE, ROLES.SUB_FRANCHISE],
      },
    ],
  },

  {
    section: 'TEST SECTION',
    items: [
      { id: 'all-tests', label: 'All Tests', href: '/portfolio/test-list', icon: 'layers', permission: 'test_list' },
      { id: 'package-list', label: 'Package Lists', href: '/portfolio/test-profile', icon: 'layers', permission: 'test_profile' },
      { id: 'reports-format', label: 'Reports Format', href: '/portfolio/sample-report', icon: 'layers', permission: 'sample_report' },
    ],
  },

  {
    section: 'STAFF',
    items: [
      { id: 'my-staff', label: 'My Staff', href: '/franchise/my-staff', icon: 'layers', permission: 'franchise_staff' },
    ],
  },

  {
    section: 'PRIME',
    items: [
      {
        id: 'prime-list',
        label: 'Prime List',
        href: '/franchise/prime-list',
        icon: 'layers',
        permission: 'franchise_prime_list',
        roles: [ROLES.SUPER_FRANCHISEE],
      },
      {
        id: 'create-prime',
        label: 'Create Prime',
        href: '/franchise/create-prime',
        icon: 'layers',
        permission: 'franchise_create_prime',
        roles: [ROLES.SUPER_FRANCHISEE],
      },
      {
        id: 'prime-credits',
        label: 'Prime Credits',
        href: '/franchise/prime-credits',
        icon: 'layers',
        permission: 'franchise_prime_credits',
        roles: [ROLES.SUPER_FRANCHISEE],
      },
    ],
  },

  {
    section: 'SUB',
    items: [
      {
        id: 'sub-franchisee',
        label: 'Sub List',
        href: '/franchise/sub-franchisee',
        icon: 'layers',
        permission: 'franchise_sub_list',
        excludeRoles: [ROLES.SUB_FRANCHISE],
      },
      {
        id: 'create-sub',
        label: 'Create Sub',
        href: '/franchise/create-sub',
        icon: 'layers',
        permission: 'franchise_create_sub',
        roles: [ROLES.FRANCHISEE],
      },
      {
        id: 'sub-franchisee-pricing',
        label: 'Sub Pricing',
        href: '/franchise/sub-franchisee-pricing',
        icon: 'layers',
        permission: 'franchise_sub_pricing',
        excludeRoles: [ROLES.SUPER_FRANCHISEE, ROLES.SUB_FRANCHISE],
      },
      {
        id: 'sub-franchisee-credits',
        label: 'Sub Credits',
        href: '/franchise/sub-franchisee-credits',
        icon: 'layers',
        permission: 'franchise_sub_credits',
        excludeRoles: [ROLES.SUB_FRANCHISE],
      },
    ],
  },

  {
    section: 'SETTINGS',
    items: [
      { id: 'update-profile', label: 'Update Profile', href: '/franchise/update-profile', icon: 'settings', permission: 'franchise_update_profile' },
      { id: 'change-password', label: 'Change Password', href: '/admin/change-password', icon: 'settings', permission: 'change_password' },
      { id: 'logout', label: 'Logout', href: '#logout', icon: 'logout', action: 'logout' },
    ],
  },
];

export function isFranchiseRole(role) {
  return FRANCHISE_ROLES.includes(role);
}

export function getNavForRole(role) {
  if (isFranchiseRole(role)) return FRANCHISE_NAV;
  return null;
}

export function getSidebarNavForRole(role) {
  if (isFranchiseRole(role)) return FRANCHISE_NAV;
  if (RECEPTION_WORKFLOW_ROLES.includes(role)) return SAMPLE_WORKFLOW_PORTAL_NAV;
  return STANDARD_NAV;
}

export { ROLES };
