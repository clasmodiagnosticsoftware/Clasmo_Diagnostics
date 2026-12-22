import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Footer from '../../components/Footer';
import Layout from '../../components/Layout';
import ClasmoReportSheet, {
  downloadClasmoReport,
  printClasmoReport,
  buildClasmoReportDownloadName,
} from '../../components/reports/ClasmoReportSheet';
import { buildReportDemographics } from '../../utils/reportDemographics';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { groupReportParameters, mergeReportValues } from '../../utils/reportDisplayValues';
import { FRANCHISE_ROLES, canVerifyReports, flagClass } from '../../utils/roles';
import '../../styles/clinical.css';

function narrativeForTest(report, testName, sampleItem) {
  const ordered = (report?.ordered_tests || []).find(
    (t) => (t.name || '').toLowerCase() === String(testName || '').toLowerCase(),
  );
  return {
    sampleType: sampleItem?.sample_type || ordered?.sample_type || 'General',
    reportNote: ordered?.report_note || sampleItem?.report_note || '',
    reportComments: ordered?.report_comments || sampleItem?.report_comments || '',
    clinicalSignificance: ordered?.clinical_significance || sampleItem?.clinical_significance || '',
    reportExtraSections: ordered?.report_extra_sections || sampleItem?.report_extra_sections || null,
  };
}

export default function ReportPreview() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [labCode, setLabCode] = useState('');
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [printing, setPrinting] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const isFranchise = FRANCHISE_ROLES.includes(user?.role);
  const canVerify = canVerifyReports(user);

  const loadByRegistrationId = useCallback(async (registrationId) => {
    setLoading(true);
    setError('');
    setMessage('');
    try {
      const data = await api.getReport(registrationId);
      setReport(data);
    } catch (err) {
      setError(err.message);
      setReport(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const searchByLabCode = async () => {
    if (!labCode.trim()) return;
    setLoading(true);
    setError('');
    try {
      const rows = await api.searchRegistrations({
        from_labcode: labCode.trim(),
        to_labcode: labCode.trim(),
        status: 'All',
      });
      if (!rows.length) {
        setError('No registration found for this lab code.');
        setReport(null);
        return;
      }
      await loadByRegistrationId(rows[0].id);
      setSearchParams({ id: String(rows[0].id) });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const id = searchParams.get('id');
    if (id) loadByRegistrationId(Number(id));
  }, [searchParams, loadByRegistrationId]);

  const valueGroups = useMemo(() => groupReportParameters(report), [report]);
  const hasReportResults = useMemo(() => {
    if (!report) return false;
    const merged = mergeReportValues(report);
    return Object.values(merged).some((value) => String(value).trim() !== '');
  }, [report]);
  const isVerified = report?.status === 'verified';
  const isEntered = report?.status === 'entered';
  const franchiseBlocked = isFranchise && report && !isVerified;
  const registrationId = report?.registration || Number(searchParams.get('id')) || null;
  const showLetterhead = searchParams.get('letterhead') !== '0';
  const autoDownload = searchParams.get('download') === '1';
  const autoPrintedRef = useRef(false);

  const demographics = useMemo(() => buildReportDemographics(report), [report]);

  const handleVerify = async () => {
    if (!registrationId) return;
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const data = await api.verifyReport(registrationId);
      setReport(data);
      setMessage('Report approved. Final report is now available to the franchisee.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handlePrint = useCallback(async ({ markPrinted = false } = {}) => {
    setPrinting(true);
    setError('');
    try {
      await printClasmoReport();
      if (markPrinted && registrationId && isVerified) {
        const data = await api.markReportPrinted(registrationId);
        setReport(data);
        setMessage('Report printed and marked as Printed / Released.');
      }
    } catch (err) {
      setError(err.message || 'Print failed.');
    } finally {
      setPrinting(false);
    }
  }, [registrationId, isVerified]);

  const handleDownload = useCallback(async () => {
    setDownloading(true);
    setError('');
    setMessage('');
    try {
      const filename = buildClasmoReportDownloadName({
        patientName: demographics.patient_name || report?.patient_name || '',
        labCode: demographics.lab_code || report?.lab_code || '',
        fallback: 'report',
      });
      await downloadClasmoReport({ filename });
      setMessage('Report downloaded. Open the file and use Print → Save as PDF for a PDF copy.');
    } catch (err) {
      setError(err.message || 'Download failed.');
    } finally {
      setDownloading(false);
    }
  }, [demographics.lab_code, demographics.patient_name, report?.lab_code, report?.patient_name]);

  useEffect(() => {
    if (!autoDownload || autoPrintedRef.current || loading || !report) return;
    if (franchiseBlocked || !hasReportResults) return;
    autoPrintedRef.current = true;
    const timer = window.setTimeout(() => {
      handleDownload().catch(() => {
        autoPrintedRef.current = false;
      });
    }, 500);
    return () => window.clearTimeout(timer);
  }, [autoDownload, loading, report, franchiseBlocked, hasReportResults, handleDownload]);

  return (
    <Layout activePage="clinical">
      <main className="dash-main">
        <h2 className="page-heading no-print">Report Preview</h2>

        {!isFranchise && (
          <section className="clinical-panel no-print">
            <div className="clinical-toolbar">
              <div className="form-row">
                <label>Lab Code</label>
                <input
                  value={labCode}
                  onChange={(e) => setLabCode(e.target.value)}
                  placeholder="Enter lab code"
                  onKeyDown={(e) => e.key === 'Enter' && searchByLabCode()}
                />
              </div>
              <button type="button" className="btn-blue" onClick={searchByLabCode}>Load Report</button>
              <Link to="/sample-scan" className="btn-outline">Scan Barcode</Link>
            </div>
          </section>
        )}

        {loading && <p className="no-print">Loading report...</p>}
        {error && <p className="login-error no-print">{error}</p>}
        {message && <p className="clinical-success-msg no-print">{message}</p>}

        {franchiseBlocked && (
          <section className="clinical-panel no-print">
            <p className="empty-msg">
              This report is not yet released. Status: <strong>{report.status}</strong>.
              The final report becomes available after pathologist cross-verification.
            </p>
            <p className="portfolio-intro">
              Lab code: {report.lab_code} · Patient: {report.patient_name}
            </p>
          </section>
        )}

        {report && !loading && !franchiseBlocked && (
          <section className="clinical-panel">
            <div className="report-preview-status no-print" style={{ marginBottom: 12 }}>
              <span className={`status-pill status-${report.status}`}>{report.status}</span>
              {report.registration_status && (
                <span className="status-pill" style={{ marginLeft: 8 }}>
                  Reg: {report.registration_status}
                </span>
              )}
              {report.entered_by_name && (
                <span style={{ marginLeft: 10, fontSize: 13, color: '#555' }}>
                  Entered by: {report.entered_by_name}
                  {report.verified_by_name ? ` · Verified by: ${report.verified_by_name}` : ''}
                </span>
              )}
            </div>

            {!hasReportResults ? (
              <p className="empty-msg no-print">
                No results entered yet.
              </p>
            ) : (
              <div className="print-clasmo-reports-root">
                {Object.entries(valueGroups).map(([testName, items]) => {
                  const narrative = narrativeForTest(report, testName, items[0]);
                  return (
                    <div key={testName} style={{ marginBottom: 20 }}>
                      <ClasmoReportSheet
                        title={testName}
                        sampleType={narrative.sampleType}
                        demographics={demographics}
                        rows={items}
                        isLive
                        isSample={false}
                        showReferenceColumn
                        showLetterhead={showLetterhead}
                        reportNote={narrative.reportNote}
                        reportComments={narrative.reportComments}
                        clinicalSignificance={narrative.clinicalSignificance}
                        reportExtraSections={narrative.reportExtraSections}
                        footerNote=""
                        actions={null}
                      />
                      <div className="no-print" style={{ marginTop: 8, fontSize: 12, color: '#667' }}>
                        {items.filter((v) => String(v.result ?? v.value ?? '').trim()).map((v) => (
                          <span key={v.id || v.parameter_id || v.parameter} style={{ marginRight: 10 }}>
                            {v.parameter_name}: <span className={`flag-badge ${flagClass(v.flag)}`}>{v.flag}</span>
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            <div className="report-preview-actions no-print">
              {canVerify && isEntered && !isVerified && (
                <button type="button" className="btn-blue" disabled={saving} onClick={handleVerify}>
                  {saving ? 'Approving…' : 'Cross-verify & Approve Final Report'}
                </button>
              )}
              {isVerified && (
                <button
                  type="button"
                  className="btn-blue"
                  disabled={printing || downloading}
                  onClick={() => handlePrint({ markPrinted: true })}
                >
                  {printing ? 'Printing…' : 'Print Final Report'}
                </button>
              )}
              {!isVerified && hasReportResults && (
                <button
                  type="button"
                  className="btn-outline"
                  disabled={printing || downloading}
                  onClick={() => handlePrint({ markPrinted: false })}
                >
                  Print Draft
                </button>
              )}
              {hasReportResults && (
                <button
                  type="button"
                  className="btn-outline"
                  disabled={printing || downloading}
                  onClick={handleDownload}
                >
                  {downloading ? 'Downloading…' : isVerified ? 'Download Report' : 'Download Draft'}
                </button>
              )}
              {canVerify && (
                <Link
                  to={`/clinical/result-entry?registrationId=${registrationId}`}
                  className="btn-outline"
                >
                  Open Entry Sheet
                </Link>
              )}
            </div>
          </section>
        )}
      </main>
      <Footer />
    </Layout>
  );
}
