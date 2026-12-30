import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import Footer from '../../components/Footer';
import Layout from '../../components/Layout';
import { api } from '../../services/api';
import { getReportSectionPaths } from '../../utils/reportSection';
import { applyCalculatedParameterValues, isCalculatedParameter } from '../../utils/calculatedParameters';
import { handleResultFieldEnter } from '../../utils/resultFieldNavigation';
import { buildSubmitValuesPayload, mergeReportValues } from '../../utils/reportDisplayValues';
import { buildReportContext, calculateResultFlag, isAbnormalFlag, selectReferenceRange } from '../../utils/resultFlags';

function referenceFor(parameter, patient) {
  return selectReferenceRange(parameter, buildReportContext({
    age_years: patient?.age_years,
    patient_age: patient?.age_years,
    age_months: patient?.age_months,
    age_days: patient?.age_days,
    gender: patient?.gender,
    patient_gender: patient?.gender,
  }));
}

function testsFromRegistration(registration) {
  const source = Array.isArray(registration?.tests) ? registration.tests : [];
  return source
    .filter((item) => item?.test && item?.test_name)
    .map((item) => ({
      id: item.test,
      name: item.test_name,
      sampleType: item.sample_type || '',
    }));
}

export default function TechnicianManualEntry() {
  const { labCode } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const reportPaths = getReportSectionPaths(location.pathname);
  const seeded = location.state?.registration?.lab_code === labCode
    ? location.state.registration
    : null;
  const [registration, setRegistration] = useState(seeded);
  const [report, setReport] = useState(null);
  const [loadingBooking, setLoadingBooking] = useState(!seeded);
  const [loadingReport, setLoadingReport] = useState(false);
  const [error, setError] = useState('');
  const [selectedTestId, setSelectedTestId] = useState(null);
  const [values, setValues] = useState({});
  const [locked, setLocked] = useState({});
  const [saving, setSaving] = useState(false);
  const [unlockingId, setUnlockingId] = useState(null);
  const [message, setMessage] = useState('');
  const messageTimer = useRef(null);
  const lockTimers = useRef({});
  const valuesRef = useRef(values);
  const registrationRef = useRef(registration);
  valuesRef.current = values;
  registrationRef.current = registration;

  useEffect(() => {
    let cancelled = false;
    api.getRegistration(labCode)
      .then((data) => {
        if (!cancelled) setRegistration(data);
      })
      .catch((err) => {
        if (!cancelled && !registrationRef.current) {
          setError(err.message || 'Could not open this booking.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingBooking(false);
      });
    return () => {
      cancelled = true;
    };
  }, [labCode]);

  useEffect(() => () => {
    window.clearTimeout(messageTimer.current);
    Object.values(lockTimers.current).forEach((timerId) => window.clearTimeout(timerId));
  }, []);

  useEffect(() => {
    if (!registration?.id) return undefined;
    const current = registrationRef.current;
    let cancelled = false;
    setLoadingReport(true);
    setReport(null);
    setSelectedTestId(null);
    api.getReport(current.id)
      .then((data) => {
        if (cancelled) return;
        setReport(data);
        setValues(mergeReportValues(data, { preserveCalculated: false }));
        const nextLocked = {};
        (data.values || []).forEach((item) => {
          if (item.locked) nextLocked[item.parameter] = true;
        });
        setLocked(nextLocked);
        const ordered = testsFromRegistration(current);
        if (ordered.length === 1) setSelectedTestId(ordered[0].id);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Could not load test parameters.');
      })
      .finally(() => {
        if (!cancelled) setLoadingReport(false);
      });
    return () => {
      cancelled = true;
    };
  }, [registration?.id]);

  const tests = useMemo(() => testsFromRegistration(registration), [registration]);
  const patient = registration?.patient;
  const patientLabel = registration?.patient_display || registration?.patient_name || 'Patient';
  const parameters = useMemo(() => {
    if (!selectedTestId || !report) return [];
    return (report.parameters || [])
      .filter((item) => item.test === selectedTestId && item.is_active !== false)
      .slice()
      .sort((left, right) => (
        (left.sort_order || 0) - (right.sort_order || 0)
        || String(left.parameter_name).localeCompare(String(right.parameter_name))
      ));
  }, [report, selectedTestId]);
  const selectedTest = tests.find((item) => item.id === selectedTestId) || null;
  const verified = report?.status === 'verified';
  const flagReport = useMemo(() => ({
    ...report,
    patient_age: report?.patient_age ?? patient?.age_years ?? 0,
    patient_gender: report?.patient_gender ?? patient?.gender ?? '',
    patient_details: patient,
  }), [report, patient]);

  function showSavedMessage() {
    setMessage('Results saved.');
    window.clearTimeout(messageTimer.current);
    messageTimer.current = window.setTimeout(() => {
      setMessage((current) => (current === 'Results saved.' ? '' : current));
    }, 4000);
  }

  function scheduleLock(parameterId) {
    window.clearTimeout(lockTimers.current[parameterId]);
    lockTimers.current[parameterId] = window.setTimeout(() => {
      lockParameter(parameterId);
    }, 5000);
  }

  async function unlockParameter(parameterId) {
    const registrationId = registrationRef.current?.id;
    const value = String(valuesRef.current[parameterId] ?? '').trim();
    if (!registrationId || !locked[parameterId]) return;
    window.clearTimeout(lockTimers.current[parameterId]);
    setUnlockingId(parameterId);
    setError('');
    try {
      const saved = await api.submitReport(registrationId, {
        values: [{ parameter_id: parameterId, value, unlock: true }],
        verify: false,
      });
      setReport(saved);
      setLocked((current) => {
        const next = { ...current };
        delete next[parameterId];
        (saved.values || []).forEach((item) => {
          if (item.locked) next[item.parameter] = true;
        });
        return next;
      });
    } catch (err) {
      setError(err.message || 'Could not unlock this result.');
    } finally {
      setUnlockingId(null);
    }
  }

  async function lockParameter(parameterId) {
    const registrationId = registrationRef.current?.id;
    const value = String(valuesRef.current[parameterId] ?? '').trim();
    if (!registrationId || !value || locked[parameterId]) return;
    setLocked((current) => ({ ...current, [parameterId]: true }));
    try {
      const saved = await api.submitReport(registrationId, {
        values: [{ parameter_id: parameterId, value, lock: true }],
        verify: false,
      });
      setReport(saved);
      setLocked((current) => {
        const next = { ...current, [parameterId]: true };
        (saved.values || []).forEach((item) => {
          if (item.locked) next[item.parameter] = true;
        });
        return next;
      });
      showSavedMessage();
    } catch (err) {
      setLocked((current) => {
        const next = { ...current };
        delete next[parameterId];
        return next;
      });
      setError(err.message || 'Could not lock this result.');
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!registration || verified || !parameters.length) return;
    const payloadValues = buildSubmitValuesPayload(parameters, values);
    if (!payloadValues.length) {
      setError('Enter at least one result before submitting.');
      return;
    }
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const saved = await api.submitReport(registration.id, {
        values: payloadValues,
        verify: false,
      });
      setReport(saved);
      const next = mergeReportValues(saved);
      const nextLocked = {};
      (saved.values || []).forEach((item) => {
        if (item.locked) nextLocked[item.parameter] = true;
      });
      setValues(next);
      setLocked((current) => ({ ...current, ...nextLocked }));
      showSavedMessage();
    } catch (err) {
      setError(err.message || 'Could not save results.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <Layout activePage={reportPaths.activePage}>
      <main className="dash-main franchise-module-page">
        <header className="franchise-booking-header">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            <ul>
              <li><Link to="/dashboard">Home</Link></li>
              <li><Link to={reportPaths.all}>All Reports</Link></li>
              <li>Enter results</li>
            </ul>
          </nav>
          <h2 className="page-heading">Enter results</h2>
          <p className="portfolio-intro">
            {registration
              ? `${patientLabel} · Booking ${registration.lab_code}${registration.barcodes ? ` · Barcode ${registration.barcodes}` : ''}`
              : `Booking ${labCode}`}
          </p>
        </header>

        <section className="franchise-module-panel manual-entry-panel" aria-label="Manual result entry">
          <div className="manual-entry-header">
            <h3>Tests for this patient</h3>
            <button type="button" className="btn-outline" onClick={() => navigate(reportPaths.all)}>
              Back to All Reports
            </button>
          </div>

          {error && <p className="login-error" role="alert">{error}</p>}
          {message && (
            <div className="result-save-toast" role="status" aria-live="polite">
              <strong>Results saved</strong>
              <span>The entered values are stored for this booking.</span>
            </div>
          )}
          {loadingBooking && !registration && <p className="portfolio-intro">Opening booking…</p>}

          {registration && tests.length === 0 && !loadingBooking && (
            <p className="portfolio-intro">This booking has no tests.</p>
          )}

          {tests.length > 0 && (
            <ul className="manual-entry-tests">
              {tests.map((test) => (
                <li key={test.id}>
                  <button
                    type="button"
                    className={test.id === selectedTestId ? 'is-active' : ''}
                    aria-pressed={test.id === selectedTestId}
                    onClick={() => {
                      setSelectedTestId(test.id);
                      setMessage('');
                      setError('');
                    }}
                  >
                    <strong>{test.name}</strong>
                    {test.sampleType ? <span>{test.sampleType}</span> : null}
                  </button>
                </li>
              ))}
            </ul>
          )}

          {selectedTest && (
            <form className="manual-entry-form" onSubmit={handleSubmit}>
              <h4>{selectedTest.name}</h4>
              {loadingReport && <p className="portfolio-intro">Loading parameters…</p>}
              {!loadingReport && verified && (
                <p className="portfolio-intro">This report is verified and can no longer be edited.</p>
              )}
              {!loadingReport && parameters.length === 0 && (
                <p className="portfolio-intro">This test has no parameters set up yet.</p>
              )}
              {parameters.length > 0 && (
                <table className="manual-entry-table">
                  <thead>
                    <tr>
                      <th>Parameter</th>
                      <th>Method</th>
                      <th>Unit</th>
                      <th>Reference range</th>
                      <th>Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {parameters.map((parameter) => {
                      const value = values[parameter.id] ?? '';
                      const abnormal = isAbnormalFlag(calculateResultFlag(value, parameter, flagReport));
                      return (
                      <tr key={parameter.id}>
                        <td>{parameter.parameter_name}</td>
                        <td>{parameter.method || '—'}</td>
                        <td>{parameter.unit || '—'}</td>
                        <td>{referenceFor(parameter, patient) || '—'}</td>
                        <td>
                          <div className="manual-entry-result">
                            <input
                              type="text"
                              className={abnormal ? 'manual-entry-result-input--abnormal' : ''}
                              value={value}
                              disabled={verified || saving || Boolean(locked[parameter.id])}
                              readOnly={isCalculatedParameter(parameter)}
                              aria-label={`Result for ${parameter.parameter_name}`}
                              onKeyDown={handleResultFieldEnter}
                              onChange={(event) => {
                                const nextValue = event.target.value;
                                const parameterId = parameter.id;
                                setValues((current) => applyCalculatedParameterValues(
                                  report?.parameters || [],
                                  { ...current, [parameterId]: nextValue },
                                ));
                                if (String(nextValue).trim()) scheduleLock(parameterId);
                                else window.clearTimeout(lockTimers.current[parameterId]);
                              }}
                            />
                            {locked[parameter.id] && (
                              <div className="manual-entry-lock-actions" role="group" aria-label="Result lock status">
                                <span className="manual-entry-locked">Locked</span>
                                <button
                                  type="button"
                                  className="manual-entry-unlock"
                                  disabled={verified || unlockingId === parameter.id}
                                  onClick={() => unlockParameter(parameter.id)}
                                >
                                  {unlockingId === parameter.id ? 'Unlocking…' : 'Unlock'}
                                </button>
                              </div>
                            )}
                          </div>
                        </td>
                      </tr>
                    );})}
                  </tbody>
                </table>
              )}
              {parameters.length > 0 && !verified && (
                <div className="manual-entry-submit">
                  <button type="submit" className="btn-primary" disabled={saving}>
                    {saving ? 'Saving…' : 'Submit results'}
                  </button>
                  {message && <p className="manual-entry-success" role="status">{message}</p>}
                </div>
              )}
            </form>
          )}
        </section>
      </main>
      <Footer />
    </Layout>
  );
}
