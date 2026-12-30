import { ROLES, SAMPLE_SCAN_ROLES } from './roles';

/** Reception and technician sample workflow modules. */
export const RECEPTION_WORKFLOW_ROLES = [ROLES.RECEPTIONIST, ROLES.TECHNICIAN];

export const RECEPTION_NAV_ITEMS = [
  {
    id: 'sample-accession',
    label: 'Sample Accession',
    href: '/reception/sample-accession',
    icon: 'chip',
    permission: 'sample_accession',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'client-all-booking',
    label: 'Client All Booking',
    href: '/reception/client-all-booking',
    icon: 'layers',
    permission: 'client_all_booking',
    roles: [ROLES.TECHNICIAN],
  },
  {
    id: 'extra-sample',
    label: 'Extra Sample',
    href: '/reception/extra-sample',
    icon: 'chip',
    permission: 'extra_sample',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'out-sources',
    label: 'Out Sources',
    href: '/reception/out-sources',
    icon: 'layers',
    permission: 'out_sources',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'out-received',
    label: 'Out Received',
    href: '/reception/out-received',
    icon: 'layers',
    permission: 'out_received',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'sample-rack',
    label: 'Sample Rack',
    href: '/reception/sample-rack',
    icon: 'layers',
    permission: 'sample_rack',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'sample-log',
    label: 'Sample Log',
    href: '/reception/sample-log',
    icon: 'layers',
    permission: 'sample_log',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
  {
    id: 'scan-log',
    label: 'Scan Log',
    href: '/reception/scan-log',
    icon: 'chip',
    permission: 'scan_log',
    roles: RECEPTION_WORKFLOW_ROLES,
  },
];

/** Minimal portal sidebar for reception and technician (Dashboard + Scan + Sample Workflow + Settings). */
export const SAMPLE_WORKFLOW_PORTAL_NAV = [
  { id: 'dashboard', label: 'Dashboard', href: '/dashboard', icon: 'dashboard', permission: 'dashboard' },
  {
    section: 'REGISTRATION SECTIONS',
    items: [
      {
        id: 'registration-entry',
        label: 'Entry Section',
        href: '/entry/new',
        icon: 'layers',
        permission: 'entry_section',
        children: [
          { label: 'New Entry', href: '/entry/new' },
          { label: 'Edit Entry', href: '/entry/list' },
          { label: 'Test Addition', href: '/entry/test-addition' },
        ],
      },
    ],
  },
  {
    section: 'SCAN',
    items: [
      {
        id: 'sample-scan',
        label: 'Sample Scan',
        href: '/sample-scan',
        icon: 'chip',
        permission: 'sample_scan',
        roles: SAMPLE_SCAN_ROLES,
      },
    ],
  },
  {
    section: 'REPORTS',
    items: [
      {
        id: 'all-reports',
        label: 'All Reports',
        href: '/reports-section/all',
        icon: 'layers',
        permission: 'all_reports',
        roles: [ROLES.TECHNICIAN],
      },
      {
        id: 'test-status',
        label: 'Test Status',
        href: '/test-result',
        icon: 'layers',
        permission: 'test_result',
        roles: [ROLES.TECHNICIAN],
      },
      {
        id: 'print-report',
        label: 'Print Report',
        href: '/clinical/report-preview',
        icon: 'layers',
        permission: 'report_preview',
        roles: [ROLES.TECHNICIAN],
      },
      {
        id: 'clinical-history',
        label: 'Clinical History',
        href: '/notifications/clinical-history',
        icon: 'chip',
        permission: 'clinical_history',
        roles: [ROLES.TECHNICIAN],
      },
      {
        id: 'report-sample',
        label: 'Report Sample',
        href: '/portfolio/sample-report',
        icon: 'layers',
        permission: 'sample_report',
        roles: [ROLES.TECHNICIAN],
      },
    ],
  },
  {
    section: 'NOTIFICATIONS',
    items: [
      {
        id: 'test-cancellation',
        label: 'Test Cancellation',
        href: '/notifications/test-cancellation',
        icon: 'layers',
        permission: 'test_cancellation',
        roles: RECEPTION_WORKFLOW_ROLES,
      },
    ],
  },
  {
    section: 'SAMPLE WORKFLOW',
    items: RECEPTION_NAV_ITEMS,
  },
  {
    section: 'SETTINGS',
    items: [
      {
        id: 'change-password',
        label: 'Change Password',
        href: '/admin/change-password',
        icon: 'settings',
        permission: 'change_password',
      },
      {
        id: 'give-feedback',
        label: 'Give Feedback',
        href: '/give-feedback',
        icon: 'give-feedback',
        permission: 'give_feedback',
      },
      { id: 'help', label: 'Help', href: '/help', icon: 'help', permission: 'help' },
      { id: 'logout', label: 'Logout', href: '#logout', icon: 'logout', action: 'logout' },
    ],
  },
];

export function usesSampleWorkflowPortalNav(role) {
  return RECEPTION_WORKFLOW_ROLES.includes(role);
}

export const RECEPTION_PAGES = [
  {
    path: 'sample-accession',
    title: 'Sample Accession',
    activePage: 'sample-accession',
    permission: 'sample_accession',
  },
  {
    path: 'extra-sample',
    title: 'Extra Sample',
    activePage: 'extra-sample',
    permission: 'extra_sample',
  },
  {
    path: 'out-sources',
    title: 'Out Sources',
    activePage: 'out-sources',
    permission: 'out_sources',
  },
  {
    path: 'out-received',
    title: 'Out Received',
    activePage: 'out-received',
    permission: 'out_received',
  },
  {
    path: 'sample-rack',
    title: 'Sample Rack',
    activePage: 'sample-rack',
    permission: 'sample_rack',
  },
  {
    path: 'sample-log',
    title: 'Sample Log',
    activePage: 'sample-log',
    permission: 'sample_log',
  },
  {
    path: 'scan-log',
    title: 'Scan Log',
    activePage: 'scan-log',
    permission: 'scan_log',
  },
];
