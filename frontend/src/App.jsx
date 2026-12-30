import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import Administration from './pages/Administration';
import AdminModule from './pages/admin/AdminModule';
import ChangePassword from './pages/admin/ChangePassword';
import RoleManagement from './pages/admin/RoleManagement';
import Membership from './pages/admin/Membership';
import CollectionCenterBoy from './pages/admin/CollectionCenterBoy';
import DiscountReason from './pages/admin/DiscountReason';
import DiscountAuthority from './pages/admin/DiscountAuthority';
import WhatsAppLogger from './pages/admin/WhatsAppLogger';
import ExpenseType from './pages/admin/ExpenseType';
import TestCategory from './pages/admin/TestCategory';
import TestDetails from './pages/admin/TestDetails';
import CollectionCenterManagement from './pages/admin/CollectionCenterManagement';
import DoctorManagement from './pages/admin/DoctorManagement';
import PatientManagement from './pages/admin/PatientManagement';
import LabConfiguration from './pages/admin/LabConfiguration';
import ServicesInArea from './pages/admin/ServicesInArea';
import CreateActivity from './pages/admin/CreateActivity';
import Activities from './pages/admin/Activities';
import FranchisePricingCredits from './pages/admin/FranchisePricingCredits';
import FranchiseSupremeList from './pages/admin/FranchiseSupremeList';
import FranchiseAddSignUp from './pages/admin/FranchiseAddSignUp';
import FranchiseBulkPricing from './pages/admin/FranchiseBulkPricing';
import FranchiseTransferPricing from './pages/admin/FranchiseTransferPricing';
import MyBusiness from './pages/MyBusiness';
import EnquireBox from './pages/EnquireBox';
import UserSignUp from './pages/UserSignUp';
import SelfPatientQuery from './pages/SelfPatientQuery';
import TestQuorum from './pages/TestQuorum';
import { getAllAdminModules, permissionForAdminModule } from './utils/adminModules';
import GiveFeedback from './pages/GiveFeedback';
import Dashboard from './pages/Dashboard';
import ElabPay from './pages/ElabPay';
import Help from './pages/Help';
import Login from './pages/Login';
import Landing from './pages/Landing';
import Registration from './pages/Registration';
import Reports from './pages/Reports';
import Search from './pages/Search';
import BarcodePrinting from './pages/BarcodePrinting';
import BarcodeLink from './pages/BarcodeLink';
import SampleScan from './pages/SampleScan';
import OpenBarcode from './pages/OpenBarcode';
import BillReceipt from './pages/BillReceipt';
import TestResultEntry from './pages/TestResultEntry';
import TestResult from './pages/TestResult';
import ReportPreview from './pages/clinical/ReportPreview';
import ResultEntry from './pages/clinical/ResultEntry';
import TestParameterMaster from './pages/clinical/TestParameterMaster';
import ParameterImport from './pages/clinical/ParameterImport';
import DeviceStub from './pages/device/DeviceStub';
import TestResultBatch from './pages/device/TestResultBatch';
import ResponsiveProvider from './components/ResponsiveProvider';
import { NavProvider } from './context/NavContext';
import { ROLES, ALL_ROLES, SAMPLE_SCAN_ROLES, USER_CREATOR_ROLES, FRANCHISE_ROLES, PATIENT_ENTRY_ROLES, TECHNICIAN_REPORT_ROLES, TEST_CANCELLATION_ROLES, PRICING_WALLET_ROLES, ADMIN_ROLES, ADMINISTRATION_ROLES, TEST_PORTFOLIO_ROLES, HOLD_STAFF_ROLES, REJECTION_STAFF_ROLES, EXTRA_SAMPLE_ROLES } from './utils/roles';
import MessageToLab from './pages/device/MessageToLab';
import PickupRequest from './pages/device/PickupRequest';
import TestList from './pages/portfolio/TestList';
import TestProfile from './pages/portfolio/TestProfile';
import SampleReport from './pages/portfolio/SampleReport';
import FranchiseStub from './pages/franchise/FranchiseStub';
import TestAddition from './pages/franchise/TestAddition';
import EditEntry from './pages/franchise/EditEntry';
import AllReports from './pages/franchise/AllReports';
import TechnicianManualEntry from './pages/franchise/TechnicianManualEntry';
import SearchReports from './pages/franchise/SearchReports';
import ReportDetail from './pages/franchise/ReportDetail';
import FindBarcode from './pages/franchise/FindBarcode';
import ClinicalHistory from './pages/franchise/ClinicalHistory';
import TestCancellation from './pages/franchise/TestCancellation';
import FranchiseHold from './pages/franchise/FranchiseHold';
import FranchiseRejection from './pages/franchise/FranchiseRejection';
import HoldTests from './pages/HoldTests';
import SampleRejection from './pages/SampleRejection';
import MakeBill from './pages/franchise/MakeBill';
import BillingList from './pages/franchise/BillingList';
import TrackLedger from './pages/franchise/TrackLedger';
import FranchiseDownstreamBulkPricing from './pages/franchise/FranchiseDownstreamBulkPricing';
import FranchiseDownstreamTransferPricing from './pages/franchise/FranchiseDownstreamTransferPricing';
import Analytics from './pages/franchise/Analytics';
import OnlinePayment from './pages/franchise/OnlinePayment';
import FranchisePrimeList from './pages/franchise/FranchisePrimeList';
import FranchisePrimeCredits from './pages/franchise/FranchisePrimeCredits';
import FranchiseSubList from './pages/franchise/FranchiseSubList';
import FranchiseSubCredits from './pages/franchise/FranchiseSubCredits';
import FranchiseCreateChild from './pages/franchise/FranchiseCreateChild';
import ReceptionModule from './pages/reception/ReceptionModule';
import OutSources from './pages/reception/OutSources';
import OutReceived from './pages/reception/OutReceived';
import SampleAccession from './pages/reception/SampleAccession';
import ClientAllBooking from './pages/reception/ClientAllBooking';
import ScanLog from './pages/reception/ScanLog';
import Scan from './pages/Scan';
import { ExtraSampleProvider } from './context/ExtraSampleContext';
import { RECEPTION_PAGES, RECEPTION_WORKFLOW_ROLES } from './utils/receptionNav';

const FRANCHISE_PAGES = [
  {
    path: 'payment-history',
    title: 'Payment History',
    activePage: 'payment-history',
    allowedRoles: [...FRANCHISE_ROLES, ...ADMIN_ROLES],
    permission: 'payment_history',
  },
  { path: 'my-staff', title: 'My Staff', activePage: 'my-staff', permission: 'franchise_staff' },
  { path: 'update-profile', title: 'Update Profile', activePage: 'update-profile', permission: 'franchise_update_profile' },
];

export default function App() {
  return (
    <AuthProvider>
      <ExtraSampleProvider>
      <BrowserRouter>
        <NavProvider>
        <ResponsiveProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/test-quorum" element={<TestQuorum />} />
          <Route path="/login" element={<Login />} />
          <Route path="/dashboard" element={<ProtectedRoute requirePermission="dashboard"><Dashboard /></ProtectedRoute>} />
          <Route path="/search" element={<ProtectedRoute requirePermission="search"><Search /></ProtectedRoute>} />
          <Route path="/open" element={<ProtectedRoute><OpenBarcode /></ProtectedRoute>} />
          <Route path="/barcode-print" element={<ProtectedRoute><BarcodePrinting /></ProtectedRoute>} />
          <Route path="/barcode-link" element={<ProtectedRoute requirePermission="barcode_link"><BarcodeLink /></ProtectedRoute>} />
          <Route
            path="/sample-scan"
            element={(
              <ProtectedRoute requirePermission="sample_scan">
                <SampleScan />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/notifications/find-barcode"
            element={(
              <ProtectedRoute requirePermission="find_barcode">
                <FindBarcode />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/notifications/clinical-history"
            element={(
              <ProtectedRoute requirePermission="clinical_history">
                <ClinicalHistory />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/notifications/test-cancellation"
            element={(
              <ProtectedRoute requirePermission="test_cancellation">
                <TestCancellation />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/notifications/scan"
            element={(
              <ProtectedRoute requirePermission="sample_scan">
                <Scan activePage="barcode-scan" />
              </ProtectedRoute>
            )}
          />
          <Route path="/notifications/extra-sample" element={<Navigate to="/notifications/scan" replace />} />
          <Route
            path="/reception/out-sources"
            element={(
              <ProtectedRoute requirePermission="out_sources">
                <OutSources />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reception/out-received"
            element={(
              <ProtectedRoute requirePermission="out_received">
                <OutReceived />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reception/extra-sample"
            element={(
              <ProtectedRoute requirePermission="extra_sample">
                <Scan activePage="extra-sample" pageTitle="Extra Sample" />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reception/sample-accession"
            element={(
              <ProtectedRoute requirePermission="sample_accession">
                <SampleAccession />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reception/client-all-booking"
            element={(
              <ProtectedRoute requirePermission="client_all_booking">
                <ClientAllBooking />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reception/scan-log"
            element={(
              <ProtectedRoute requirePermission="scan_log">
                <ScanLog />
              </ProtectedRoute>
            )}
          />
          {RECEPTION_PAGES.filter((page) => !['out-sources', 'out-received', 'extra-sample', 'sample-accession', 'scan-log'].includes(page.path)).map((page) => (
            <Route
              key={page.path}
              path={`/reception/${page.path}`}
              element={(
                <ProtectedRoute requirePermission={page.permission}>
                  <ReceptionModule
                    title={page.title}
                    activePage={page.activePage}
                  />
                </ProtectedRoute>
              )}
            />
          ))}
          <Route
            path="/hold-tests"
            element={(
              <ProtectedRoute requirePermission="hold_tests">
                <HoldTests />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/sample-rejection"
            element={(
              <ProtectedRoute requirePermission="sample_rejection">
                <SampleRejection />
              </ProtectedRoute>
            )}
          />
          <Route path="/bill-receipt" element={<ProtectedRoute requirePermission="registration"><BillReceipt /></ProtectedRoute>} />
          <Route path="/test-result-entry" element={<ProtectedRoute requirePermission="test_result_entry"><TestResultEntry /></ProtectedRoute>} />
          <Route path="/registration" element={<ProtectedRoute requirePermission="entry_section"><Navigate to="/entry/new" replace /></ProtectedRoute>} />
          <Route
            path="/entry"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <Navigate to="/entry/new" replace />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/entry/new"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <Registration
                  activePage="registration-entry"
                  pageTitle="New Entry"
                  successNoun="Entry"
                />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/entry/list"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <EditEntry />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/entry/test-addition"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <TestAddition />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reports-section"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <Navigate to="/reports-section/all" replace />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reports-section/all"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <AllReports />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reports-section/all/enter/:labCode"
            element={(
              <ProtectedRoute requirePermission="test_result_entry">
                <TechnicianManualEntry />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reports-section/search"
            element={(
              <ProtectedRoute requirePermission="search_reports">
                <SearchReports />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/reports-section/detail/:labCode"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <ReportDetail />
              </ProtectedRoute>
            )}
          />
          <Route path="/test-result" element={<ProtectedRoute requirePermission="test_result"><TestResult /></ProtectedRoute>} />
          <Route path="/portfolio/test-list" element={<ProtectedRoute requirePermission="test_list"><TestList /></ProtectedRoute>} />
          <Route path="/portfolio/test-profile" element={<ProtectedRoute requirePermission="test_profile"><TestProfile /></ProtectedRoute>} />
          <Route path="/admin/test-profile" element={<Navigate to="/portfolio/test-profile" replace />} />
          <Route path="/portfolio/sample-report" element={<ProtectedRoute requirePermission="sample_report"><SampleReport /></ProtectedRoute>} />
          <Route path="/user-signup" element={<ProtectedRoute requirePermission="user_signup"><UserSignUp /></ProtectedRoute>} />
          <Route path="/enquire-box" element={<ProtectedRoute adminOnly><EnquireBox /></ProtectedRoute>} />
          <Route path="/self-patient-query" element={<ProtectedRoute><SelfPatientQuery /></ProtectedRoute>} />
          <Route path="/give-feedback" element={<ProtectedRoute requirePermission="give_feedback"><GiveFeedback /></ProtectedRoute>} />
          <Route path="/admin/enquiries" element={<Navigate to="/enquire-box" replace />} />
          <Route path="/administration" element={<ProtectedRoute requirePermission="administration"><Administration /></ProtectedRoute>} />
          <Route path="/my-business" element={<ProtectedRoute allowedRoles={[ROLES.SUPER_ADMIN]}><MyBusiness /></ProtectedRoute>} />
          <Route path="/admin/change-password" element={<ProtectedRoute requirePermission="change_password"><ChangePassword /></ProtectedRoute>} />
          <Route path="/admin/role-management" element={<ProtectedRoute allowedRoles={[ROLES.SUPER_ADMIN]}><RoleManagement /></ProtectedRoute>} />
          <Route path="/admin/membership" element={<ProtectedRoute requirePermission="admin_membership"><Membership /></ProtectedRoute>} />
          <Route path="/admin/collection-center-boy" element={<ProtectedRoute requirePermission="admin_collection_center_boy"><CollectionCenterBoy /></ProtectedRoute>} />
          <Route path="/admin/discount-reason" element={<ProtectedRoute requirePermission="admin_discount_reason"><DiscountReason /></ProtectedRoute>} />
          <Route path="/admin/discount-authority" element={<ProtectedRoute requirePermission="admin_discount_authority"><DiscountAuthority /></ProtectedRoute>} />
          <Route path="/admin/whatsapp-logger" element={<ProtectedRoute requirePermission="admin_whatsapp_logger"><WhatsAppLogger /></ProtectedRoute>} />
          <Route path="/expense-type" element={<ProtectedRoute requirePermission="expense_type"><ExpenseType /></ProtectedRoute>} />
          <Route path="/admin/expense-type" element={<Navigate to="/expense-type" replace />} />
          <Route path="/notes" element={<Navigate to="/portfolio/sample-report" replace />} />
          <Route path="/admin/notes" element={<Navigate to="/portfolio/sample-report" replace />} />
          <Route path="/admin/test-details" element={<ProtectedRoute requirePermission="admin_test_details"><TestDetails /></ProtectedRoute>} />
          <Route path="/admin/test-category" element={<ProtectedRoute requirePermission="admin_test_category"><TestCategory /></ProtectedRoute>} />
          <Route path="/admin/collection-center-management" element={<ProtectedRoute requirePermission="admin_collection_center_management"><CollectionCenterManagement /></ProtectedRoute>} />
          <Route path="/admin/doctor-management" element={<ProtectedRoute requirePermission="admin_doctor_management"><DoctorManagement /></ProtectedRoute>} />
          <Route path="/admin/patient-management" element={<ProtectedRoute requirePermission="admin_patient_management"><PatientManagement /></ProtectedRoute>} />
          <Route path="/admin/lab-configuration" element={<ProtectedRoute requirePermission="admin_lab_configuration"><LabConfiguration /></ProtectedRoute>} />
          <Route path="/admin/services-in-area" element={<ProtectedRoute requirePermission="admin_services_in_area"><ServicesInArea /></ProtectedRoute>} />
          <Route path="/admin/create-activity" element={<ProtectedRoute requirePermission="admin_create_activity"><CreateActivity /></ProtectedRoute>} />
          <Route path="/admin/activities" element={<ProtectedRoute requirePermission="admin_activities"><Activities /></ProtectedRoute>} />
          <Route path="/admin/franchise-pricing-credits" element={<ProtectedRoute requirePermission="admin_franchise_credits"><FranchisePricingCredits /></ProtectedRoute>} />
          <Route path="/admin/list-franchisee" element={<ProtectedRoute requirePermission="admin_list_franchisee"><FranchiseSupremeList /></ProtectedRoute>} />
          <Route path="/admin/add-franchisee" element={<ProtectedRoute requirePermission="admin_add_franchisee"><FranchiseAddSignUp /></ProtectedRoute>} />
          <Route path="/admin/franchise-bulk-pricing" element={<ProtectedRoute requirePermission="admin_franchise_pricing"><FranchiseBulkPricing /></ProtectedRoute>} />
          <Route path="/admin/franchise-transfer-pricing" element={<ProtectedRoute requirePermission="admin_transfer_price"><FranchiseTransferPricing /></ProtectedRoute>} />
          {getAllAdminModules()
            .filter((module) => !['change-password', 'role-management', 'membership', 'collection-center-boy', 'discount-reason', 'discount-authority', 'whatsapp-logger', 'expense-type', 'notes', 'remove-test-with-parameters', 'test-details', 'test-category', 'test-profile', 'collection-center-management', 'doctor-management', 'patient-management', 'lab-configuration', 'services-in-area', 'create-activity', 'activities', 'franchise-pricing-credits'].includes(module.slug))
            .map((module) => (
            <Route
              key={module.slug}
              path={module.path}
              element={(
                <ProtectedRoute requirePermission={permissionForAdminModule(module)}>
                  <AdminModule module={module} />
                </ProtectedRoute>
              )}
            />
          ))}
          <Route path="/reports" element={<ProtectedRoute requirePermission="reports"><Reports /></ProtectedRoute>} />
          <Route path="/elab-pay" element={<ProtectedRoute requirePermission="elab_pay"><ElabPay /></ProtectedRoute>} />
          <Route path="/help" element={<ProtectedRoute requirePermission="help"><Help /></ProtectedRoute>} />
          <Route path="/clinical/test-parameters" element={<ProtectedRoute requirePermission="test_parameters"><TestParameterMaster /></ProtectedRoute>} />
          <Route path="/clinical/parameter-import" element={<ProtectedRoute requirePermission="test_parameters"><ParameterImport /></ProtectedRoute>} />
          <Route path="/clinical/result-entry" element={<ProtectedRoute requirePermission="result_entry"><ResultEntry /></ProtectedRoute>} />
          <Route path="/clinical/report-preview" element={<ProtectedRoute requirePermission="report_preview"><ReportPreview /></ProtectedRoute>} />
          <Route path="/device/pickup-request" element={<ProtectedRoute requirePermission="device_request"><PickupRequest /></ProtectedRoute>} />
          <Route path="/device/patient-appointment" element={<ProtectedRoute requirePermission="device_request"><DeviceStub title="Patient Appointment" /></ProtectedRoute>} />
          <Route path="/device/message-to-lab" element={<ProtectedRoute requirePermission="device_request"><MessageToLab /></ProtectedRoute>} />
          <Route path="/device/schedular" element={<ProtectedRoute requirePermission="device_request"><DeviceStub title="Schedular" /></ProtectedRoute>} />
          <Route path="/device/trip-management" element={<ProtectedRoute requirePermission="device_request"><DeviceStub title="Trip Management" /></ProtectedRoute>} />
          <Route path="/device/batch-upload" element={<ProtectedRoute requirePermission="device_request"><DeviceStub title="Batch Upload"><input type="file" accept=".csv,.xlsx" /></DeviceStub></ProtectedRoute>} />
          <Route path="/device/test-result-batch" element={<ProtectedRoute requirePermission="device_request"><TestResultBatch /></ProtectedRoute>} />
          <Route
            path="/franchise/analytics"
            element={(
              <ProtectedRoute requirePermission="franchise_analytics">
                <Analytics />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-booking/new"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <Registration
                  activePage="manage-booking"
                  pageTitle="New Entry"
                  successNoun="Booking"
                />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-booking/list"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <EditEntry />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-booking/test-addition"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <TestAddition />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-reports/all"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <AllReports />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-reports/search"
            element={(
              <ProtectedRoute requirePermission="search_reports">
                <SearchReports />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-reports/detail/:labCode"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <ReportDetail />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/find-barcode"
            element={(
              <ProtectedRoute requirePermission="find_barcode">
                <FindBarcode />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/clinical-history"
            element={(
              <ProtectedRoute requirePermission="clinical_history">
                <ClinicalHistory />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/test-cancellation"
            element={(
              <ProtectedRoute requirePermission="test_cancellation">
                <TestCancellation />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/hold"
            element={(
              <ProtectedRoute requirePermission="hold_tests">
                <FranchiseHold />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/rejection"
            element={(
              <ProtectedRoute requirePermission="sample_rejection">
                <FranchiseRejection />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/make-bill"
            element={(
              <ProtectedRoute requirePermission="make_bill">
                <MakeBill />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/billing-list"
            element={(
              <ProtectedRoute requirePermission="billing_list">
                <BillingList />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/track-ledger"
            element={(
              <ProtectedRoute requirePermission="track_ledger">
                <TrackLedger />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/pricing-credits"
            element={(
              <ProtectedRoute requirePermission="pricing_credits">
                <FranchisePricingCredits franchiseMode />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/online-payment"
            element={(
              <ProtectedRoute requirePermission="online_payment">
                <OnlinePayment />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/franchisee-pricing"
            element={(
              <ProtectedRoute requirePermission="franchise_prime_pricing">
                <FranchiseDownstreamBulkPricing forcedRole={ROLES.SUPER_FRANCHISEE} />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/franchisee-transfer-pricing"
            element={(
              <ProtectedRoute requirePermission="franchise_prime_pricing">
                <FranchiseDownstreamTransferPricing forcedRole={ROLES.SUPER_FRANCHISEE} />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/sub-franchisee-pricing"
            element={(
              <ProtectedRoute requirePermission="franchise_sub_pricing">
                <FranchiseDownstreamBulkPricing forcedRole={ROLES.FRANCHISEE} />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/sub-franchisee-transfer-pricing"
            element={(
              <ProtectedRoute requirePermission="franchise_sub_pricing">
                <FranchiseDownstreamTransferPricing forcedRole={ROLES.FRANCHISEE} />
              </ProtectedRoute>
            )}
          />
          <Route path="/franchise/clinical" element={<Navigate to="/franchise/clinical-history" replace />} />
          <Route
            path="/franchise/scan"
            element={(
              <ProtectedRoute requirePermission="extra_sample">
                <Scan activePage="barcode-scan" />
              </ProtectedRoute>
            )}
          />
          <Route path="/franchise/extra-sample" element={<Navigate to="/franchise/scan" replace />} />
          <Route
            path="/franchise/prime-list"
            element={(
              <ProtectedRoute requirePermission="franchise_prime_list">
                <FranchisePrimeList />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/prime-credits"
            element={(
              <ProtectedRoute requirePermission="franchise_prime_credits">
                <FranchisePrimeCredits />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/sub-franchisee"
            element={(
              <ProtectedRoute requirePermission="franchise_sub_list">
                <FranchiseSubList />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/sub-franchisee-credits"
            element={(
              <ProtectedRoute requirePermission="franchise_sub_credits">
                <FranchiseSubCredits />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/create-prime"
            element={(
              <ProtectedRoute requirePermission="franchise_create_prime">
                <FranchiseCreateChild mode="supreme_prime" />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/create-sub"
            element={(
              <ProtectedRoute requirePermission="franchise_create_sub">
                <FranchiseCreateChild mode="prime_sub" />
              </ProtectedRoute>
            )}
          />
          {FRANCHISE_PAGES.map((page) => (
            <Route
              key={page.path}
              path={`/franchise/${page.path}`}
              element={(
                <ProtectedRoute requirePermission={page.permission}>
                  <FranchiseStub
                    title={page.title}
                    activePage={page.activePage}
                  />
                </ProtectedRoute>
              )}
            />
          ))}
          <Route
            path="/franchise/manage-booking"
            element={(
              <ProtectedRoute requirePermission="entry_section">
                <Navigate to="/franchise/manage-booking/new" replace />
              </ProtectedRoute>
            )}
          />
          <Route
            path="/franchise/manage-reports"
            element={(
              <ProtectedRoute requirePermission="all_reports">
                <Navigate to="/franchise/manage-reports/all" replace />
              </ProtectedRoute>
            )}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </ResponsiveProvider>
        </NavProvider>
      </BrowserRouter>
      </ExtraSampleProvider>
    </AuthProvider>
  );
}
