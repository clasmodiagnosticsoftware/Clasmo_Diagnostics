import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Footer from '../../components/Footer';
import Layout from '../../components/Layout';
import ClasmoReportSheet, {
  downloadClasmoReport,
  printClasmoReport,
  buildClasmoReportDownloadName,
} from '../../components/reports/ClasmoReportSheet';
import { formatPatientTypeLabel, formatReportDateTime } from '../../utils/reportDemographics';
import ReportFormatEditor from './ReportFormatEditor';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { isFranchiseRole } from '../../utils/franchiseNav';
import { applyCalculatedSampleValues } from '../../utils/calculatedParameters';
import { filterPorCatalogPdfs } from '../../utils/porCatalog';
import { ADMIN_ROLES } from '../../utils/roles';
import { parseSampleTypes } from '../../utils/sampleTypeUtils';
import '../../styles/clinical.css';

function testIdFromQuery(list, preferredName = '') {
  const queryName = String(preferredName || '').trim();
  if (!queryName) return '';
  const match = list.find(
    (test) => (test.name || '').toLowerCase() === queryName.toLowerCase(),
  );
  return match ? String(match.id) : '';
}

const PLACEHOLDER_DEMOGRAPHICS = {
  patient_name: '',
  age_gender: '',
  lab_code: '',
  registration_date: '',
  doctor_name: '',
  barcode: '',
  sample_collected_at: '',
  reported_on: '',
  patient_type: '',
  affiliation: '',
  pathologist_name: '',
};

export default function SampleReport() {
  const { user } = useAuth();
  const franchise = isFranchiseRole(user?.role);
  const isAdmin = ADMIN_ROLES.includes(user?.role);
  const [searchParams, setSearchParams] = useSearchParams();
  const [tests, setTests] = useState([]);
  const [formats, setFormats] = useState([]);
  const [parameters, setParameters] = useState([]);
  const [search, setSearch] = useState(searchParams.get('q') || '');
  const [selectedId, setSelectedId] = useState('');
  const [loading, setLoading] = useState(true);
  const [paramsLoading, setParamsLoading] = useState(false);
  const [error, setError] = useState('');
  const [barcodeInput, setBarcodeInput] = useState(searchParams.get('barcode') || '');
  const [patientReport, setPatientReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState('');
  const [packageInfo, setPackageInfo] = useState(null);
  const [packageReports, setPackageReports] = useState([]);
  const [packageLoading, setPackageLoading] = useState(false);
  const [packageError, setPackageError] = useState('');
  const [downloading, setDownloading] = useState(false);
  const [editorMode, setEditorMode] = useState('');
  const [formatRevision, setFormatRevision] = useState(0);

  const packageId = (searchParams.get('package') || '').trim();
  const packageMode = Boolean(packageId);
  const openCreateFromNav = searchParams.get('create') === '1';
  const openEditFromNav = searchParams.get('edit') === '1';

  function clearCreateQueryParam() {
    const next = new URLSearchParams(searchParams);
    let changed = false;
    if (next.has('create')) {
      next.delete('create');
      changed = true;
    }
    if (next.has('edit')) {
      next.delete('edit');
      changed = true;
    }
    if (changed) setSearchParams(next, { replace: true });
  }

  useEffect(() => {
    Promise.all([
      api.getTests(),
      api.getReportFormats().catch(() => []),
    ])
      .then(([rows, formatRows]) => {
        const list = Array.isArray(rows) ? rows : [];
        setTests(list);
        setFormats(Array.isArray(formatRows) ? formatRows : []);
        if (!searchParams.get('package')) {
          setSelectedId(testIdFromQuery(list, searchParams.get('test') || ''));
        }
      })
      .catch((err) => setError(err.message || 'Could not load tests.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!isAdmin || packageMode) return;
    if (openCreateFromNav) setEditorMode('create');
    else if (openEditFromNav) setEditorMode('edit');
  }, [isAdmin, openCreateFromNav, openEditFromNav, packageMode]);

  useEffect(() => {
    if (!packageId) {
      setPackageInfo(null);
      setPackageReports([]);
      setPackageError('');
      return undefined;
    }
    let cancelled = false;
    setPackageLoading(true);
    setPackageError('');
    setPatientReport(null);
    (async () => {
      try {
        const packages = await api.getTestPackages({ id: packageId });
        const pkg = Array.isArray(packages) ? packages[0] : null;
        if (!pkg) {
          throw new Error('Profile not found.');
        }
        const ids = Array.isArray(pkg.included_test_ids) ? pkg.included_test_ids : [];
        if (!ids.length) {
          throw new Error('This profile has no tests yet.');
        }
        const data = await api.generateSampleReports({
          test_ids: ids.join(','),
          limit: String(Math.max(ids.length, 1)),
        });
        if (cancelled) return;
        setPackageInfo(pkg);
        setPackageReports(Array.isArray(data?.reports) ? data.reports : []);
      } catch (err) {
        if (!cancelled) {
          setPackageInfo(null);
          setPackageReports([]);
          setPackageError(err.message || 'Could not load profile report formats.');
        }
      } finally {
        if (!cancelled) setPackageLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [packageId]);

  useEffect(() => {
    if (!packageMode || packageLoading || packageError || !packageReports.length) {
      return undefined;
    }
    const timer = window.setTimeout(() => {
      printClasmoReport();
    }, 700);
    return () => window.clearTimeout(timer);
  }, [packageMode, packageLoading, packageError, packageReports]);

  useEffect(() => {
    if (!selectedId || patientReport) {
      if (!selectedId) setParameters([]);
      return undefined;
    }
    let cancelled = false;
    setParamsLoading(true);
    api.getTestParameters({ test_id: selectedId, active_only: 'true' })
      .then((rows) => {
        if (cancelled) return;
        const list = Array.isArray(rows) ? rows : [];
        list.sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0) || String(a.parameter_name).localeCompare(String(b.parameter_name)));
        setParameters(applyCalculatedSampleValues(list));
      })
      .catch(() => {
        if (!cancelled) setParameters([]);
      })
      .finally(() => {
        if (!cancelled) setParamsLoading(false);
      });
    return () => { cancelled = true; };
  }, [selectedId, patientReport, formatRevision]);

  useEffect(() => {
    const fromUrl = (searchParams.get('barcode') || '').trim();
    if (!fromUrl) return;
    setBarcodeInput(fromUrl);
    loadPatientReport(fromUrl);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return tests;
    return tests.filter((test) => test.name?.toLowerCase().includes(q));
  }, [tests, search]);

  const selectedTest = useMemo(
    () => tests.find((test) => String(test.id) === String(selectedId)) || null,
    [tests, selectedId],
  );

  const linkedFormats = useMemo(() => {
    if (!selectedId) return [];
    return formats.filter((asset) => String(asset.test) === String(selectedId));
  }, [formats, selectedId]);

  const masterFormats = useMemo(
    () => formats.filter((asset) => !asset.test && /master|letterhead|clasmo/i.test(asset.title || '')),
    [formats],
  );

  const sampleTypes = patientReport?.sample_types?.length
    ? patientReport.sample_types
    : (selectedTest ? parseSampleTypes(selectedTest.sample_type) : ['General']);

  async function loadPatientReport(barcode) {
    const value = (barcode || '').trim();
    if (!value) {
      setReportError('Enter or scan a sample barcode.');
      return;
    }
    setReportLoading(true);
    setReportError('');
    try {
      const data = await api.getPatientReportByBarcode(value, { test: 'cbc' });
      setPatientReport(data);
      setSearchParams({ barcode: value });
      if (data.test_name) {
        const match = tests.find((t) => t.name === data.test_name);
        if (match) setSelectedId(String(match.id));
      }
    } catch (err) {
      setPatientReport(null);
      setReportError(err.message || 'Could not load patient report for this barcode.');
    } finally {
      setReportLoading(false);
    }
  }

  async function removeCatalogTest(testId, testLabel) {
    const label = (testLabel || 'this test').trim();
    if (!window.confirm(`Remove "${label}" from the catalog? This cannot be undone.`)) return false;
    try {
      await api.deleteReportFormat(testId);
      setTests((prev) => prev.filter((test) => test.id !== testId));
      setError('');
      if (String(selectedId) === String(testId)) {
        setSelectedId('');
        setParameters([]);
      }
      clearCreateQueryParam();
      setEditorMode('');
      return true;
    } catch (err) {
      setError(err.message || 'Could not remove this test.');
      return false;
    }
  }

  async function handleRemoveSelectedTest() {
    if (!selectedTest?.id) return;
    await removeCatalogTest(selectedTest.id, selectedTest.name);
  }

  function handleTestRemoved(removedId) {
    setTests((prev) => prev.filter((test) => test.id !== removedId));
    if (String(selectedId) === String(removedId)) {
      setSelectedId('');
      setParameters([]);
    }
    clearCreateQueryParam();
    setEditorMode('');
  }

  function clearPatientReport() {
    setPatientReport(null);
    setReportError('');
    setBarcodeInput('');
    setSearchParams({});
  }

  function handleBarcodeSubmit(e) {
    e.preventDefault();
    loadPatientReport(barcodeInput);
  }

  const isLive = Boolean(patientReport?.found);
  const demographics = isLive
    ? {
      ...(patientReport?.demographics || PLACEHOLDER_DEMOGRAPHICS),
      patient_type: formatPatientTypeLabel(patientReport?.demographics?.patient_type || ''),
      sample_collected_at: formatReportDateTime(patientReport?.demographics?.sample_collected_at || ''),
      reported_on: formatReportDateTime(patientReport?.demographics?.reported_on || ''),
      registration_date: formatReportDateTime(patientReport?.demographics?.registration_date || ''),
    }
    : PLACEHOLDER_DEMOGRAPHICS;
  const title = patientReport?.test_name || selectedTest?.name || '';

  const handleDownloadPdf = useCallback(async () => {
    setDownloading(true);
    setReportError('');
    try {
      const filename = buildClasmoReportDownloadName({
        patientName: demographics.patient_name || '',
        labCode: demographics.lab_code || '',
        fallback: title || packageInfo?.name || 'sample-report',
      });
      await downloadClasmoReport({ filename });
    } catch (err) {
      setReportError(err.message || 'Download failed.');
    } finally {
      setDownloading(false);
    }
  }, [demographics.lab_code, demographics.patient_name, title, packageInfo?.name]);
  const liveRows = (patientReport?.rows || [])
    .map((row) => ({
      ...row,
      id: row.parameter_id,
      result: row.result,
    }))
    .filter((row) => String(row.result ?? '').trim() !== '');
  const sampleRows = parameters.map((param) => ({
    ...param,
    result: (param.sample_value || '').trim(),
  }));
  const sheetRows = isLive ? liveRows : sampleRows;
  const porPdfs = useMemo(
    () => filterPorCatalogPdfs(formats, { hidePriceCatalog: franchise }),
    [formats, franchise],
  );

  return (
    <Layout activePage={franchise ? 'reports-format' : 'test-portfolio'}>
      <main className={`dash-main portfolio-page${franchise ? ' franchise-module-page' : ''}`}>
        <nav className="breadcrumb" aria-label="Breadcrumb">
          <ul>
            <li><Link to="/dashboard">Home</Link></li>
            {franchise ? <li>Test Section</li> : <li><Link to="/portfolio/test-list">Test Portfolio</Link></li>}
            <li>Reports Format</li>
          </ul>
        </nav>

        <div className="report-format-heading-row">
          <h2 className="page-heading">
            {packageMode && packageInfo
              ? `Reports Format — ${packageInfo.name}`
              : 'Reports Format'}
          </h2>
          {isAdmin && !packageMode && (
            <div className="report-format-heading-actions no-print">
              <button type="button" className="btn-blue" onClick={() => setEditorMode('create')}>
                Create report format
              </button>
              <button type="button" className="btn-outline" onClick={() => setEditorMode('edit')}>
                Edit report format
              </button>
              <button
                type="button"
                className="btn-outline report-format-remove-test"
                disabled={!selectedTest}
                onClick={handleRemoveSelectedTest}
              >
                Remove test
              </button>
            </div>
          )}
        </div>
        {error && isAdmin && !packageMode && (
          <p className="login-error no-print" role="alert">{error}</p>
        )}
        {isAdmin && editorMode && !packageMode && (
          <ReportFormatEditor
            key={editorMode}
            mode={editorMode}
            tests={tests}
            selectedTest={selectedTest}
            onCancel={() => {
              clearCreateQueryParam();
              setEditorMode('');
            }}
            onSaved={(saved) => {
              setTests((prev) => {
                const next = prev.filter((test) => test.id !== saved.id);
                next.push({
                  ...saved,
                  short_name: '',
                  test_code: '',
                  category_name: null,
                });
                next.sort((a, b) => String(a.name).localeCompare(String(b.name)));
                return next;
              });
              setSelectedId(String(saved.id));
              setPatientReport(null);
              setFormatRevision((value) => value + 1);
              clearCreateQueryParam();
              setEditorMode('');
            }}
            onRemoved={handleTestRemoved}
          />
        )}
        {porPdfs.length > 0 && (
          <div className="all-tests-por-links">
            {porPdfs.map((pdf) => (
              <a
                key={pdf.id}
                href={pdf.file_url || pdf.external_url}
                target="_blank"
                rel="noreferrer"
              >
                {pdf.title}
              </a>
            ))}
          </div>
        )}

        <section className={`content-panel portfolio-panel${franchise ? ' franchise-module-panel' : ''}`}>
          <h3 className="test-addition-subtitle">
            {packageMode ? 'Profile report formats' : 'Interactive sample preview'}
          </h3>
          {packageMode ? (
            <div className="sample-report-barcode-bar no-print">
              <Link to="/portfolio/test-profile" className="sample-report-btn sample-report-btn--secondary">
                ← Back to Test Profile
              </Link>
              <button
                type="button"
                className="sample-report-btn sample-report-btn--secondary"
                onClick={() => { printClasmoReport(); }}
                disabled={packageLoading || !packageReports.length}
              >
                Print ({packageReports.length || 0} sheets)
              </button>
              <button
                type="button"
                className="sample-report-btn"
                onClick={handleDownloadPdf}
                disabled={downloading || packageLoading || !packageReports.length}
              >
                {downloading ? 'Downloading…' : 'Download PDF'}
              </button>
            </div>
          ) : (
            <form className="sample-report-barcode-bar" onSubmit={handleBarcodeSubmit}>
              <label>
                <span>Sample barcode</span>
                <input
                  value={barcodeInput}
                  onChange={(e) => setBarcodeInput(e.target.value)}
                  placeholder="Scan barcode to load live patient report"
                  autoComplete="off"
                />
              </label>
              <button type="submit" className="sample-report-btn" disabled={reportLoading}>
                {reportLoading ? 'Loading…' : 'Load patient report'}
              </button>
              {isLive && (
                <button type="button" className="sample-report-btn sample-report-btn--secondary" onClick={clearPatientReport}>
                  Clear / format preview
                </button>
              )}
              <button
                type="button"
                className="sample-report-btn sample-report-btn--secondary"
                onClick={() => { printClasmoReport(); }}
                disabled={!isLive && !selectedTest}
              >
                Print / PDF
              </button>
              <button
                type="button"
                className="sample-report-btn"
                onClick={handleDownloadPdf}
                disabled={downloading || (!isLive && !selectedTest)}
              >
                {downloading ? 'Downloading…' : 'Download PDF'}
              </button>
            </form>
          )}
          {reportError && <p className="change-password-message error">{reportError}</p>}
          {packageError && <p className="change-password-message error">{packageError}</p>}
          {isLive && patientReport.message && (
            <p className="change-password-message">{patientReport.message}</p>
          )}

          {packageMode ? (
            <div className="portfolio-sample-preview print-clasmo-reports-root">
              {packageLoading && <p>Loading profile report formats…</p>}
              {!packageLoading && !packageError && packageReports.length === 0 && (
                <p className="portfolio-empty">No report formats found for this profile.</p>
              )}
              {!packageLoading && packageReports.map((report, index) => (
                <ClasmoReportSheet
                  key={report.test_id || index}
                  title={report.test_name}
                  sampleType={parseSampleTypes(report.sample_type)}
                  demographics={PLACEHOLDER_DEMOGRAPHICS}
                  rows={(report.parameters || []).map((param) => ({
                    ...param,
                    result: '',
                    sample_value: '',
                  }))}
                  isLive={false}
                  isSample
                  showLetterhead
                  showReferenceColumn
                  reportNote={report.report_note || ''}
                  reportComments={report.report_comments || ''}
                  clinicalSignificance={report.clinical_significance || ''}
                  reportExtraSections={report.report_extra_sections || null}
                  emptyMessage="No parameters for this test yet."
                  footerNote=""
                />
              ))}
            </div>
          ) : (
            <div className="portfolio-sample-layout">
              <aside className="portfolio-sample-picker no-print">
                <label className="portfolio-search">
                  <span>Find test</span>
                  <input
                    type="search"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Type to search… e.g. 17 OH"
                    disabled={isLive}
                  />
                </label>

                {loading && <p>Loading tests…</p>}
                {error && <p className="change-password-message error">{error}</p>}

                {!loading && !error && (
                  <ul className="portfolio-test-picker-list" role="listbox" aria-label="Tests">
                    {filtered.map((test) => (
                      <li key={test.id}>
                        <button
                          type="button"
                          className={`portfolio-test-picker-item${String(test.id) === String(selectedId) ? ' is-active' : ''}`}
                          onClick={() => {
                            if (isLive) return;
                            setSelectedId(String(test.id));
                          }}
                          disabled={isLive}
                        >
                          {test.name}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </aside>

              <div className="portfolio-sample-preview print-clasmo-reports-root">
                {!selectedTest && !isLive ? (
                  <p className="portfolio-empty">Select a test to view its sample report.</p>
                ) : (
                  <ClasmoReportSheet
                    title={title}
                    sampleType={sampleTypes}
                    demographics={demographics}
                    rows={sheetRows}
                    isLive={isLive}
                    isSample={!isLive}
                    loading={!isLive && paramsLoading}
                    showLetterhead
                    showReferenceColumn
                    reportNote={selectedTest?.report_note || ''}
                    reportComments={selectedTest?.report_comments || ''}
                    clinicalSignificance={selectedTest?.clinical_significance || ''}
                    reportExtraSections={selectedTest?.report_extra_sections || null}
                    emptyMessage={
                      isAdmin
                        ? 'No parameters for this test yet. Add parameters from Administration or Parameter Import.'
                        : 'No parameters for this test yet. Ask an admin to import parameters.'
                    }
                    linkedFiles={(
                      (linkedFormats.length > 0 || masterFormats.length > 0) ? (
                        <div className="sample-report-linked-files no-print">
                          {[...masterFormats, ...linkedFormats].map((asset) => {
                            const href = asset.file_url || asset.external_url;
                            if (!href) return null;
                            return (
                              <a
                                key={asset.id}
                                href={href}
                                target="_blank"
                                rel="noreferrer"
                                className="sample-report-btn sample-report-btn--secondary"
                              >
                                Open {asset.title} PDF
                              </a>
                            );
                          })}
                        </div>
                      ) : null
                    )}
                    footerNote=""
                    actions={(
                      <>
                        <Link to="/clinical/result-entry" className="sample-report-btn">
                          Open Result Entry
                        </Link>
                        <Link to="/clinical/report-preview" className="sample-report-btn sample-report-btn--secondary">
                          Open Live Report Preview
                        </Link>
                        <Link to="/clinical/parameter-import" className="sample-report-btn sample-report-btn--secondary">
                          Edit Parameters Later
                        </Link>
                        <Link to="/portfolio/test-list" className="sample-report-btn sample-report-btn--secondary">
                          Back to Test List
                        </Link>
                      </>
                    )}
                  />
                )}
              </div>
            </div>
          )}
        </section>
      </main>
      <Footer />
    </Layout>
  );
}
