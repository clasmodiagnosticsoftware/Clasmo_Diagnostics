import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Footer from '../components/Footer';
import Layout from '../components/Layout';
import { QrScanButton } from '../components/QrCameraScanner';
import SampleScanResultPanel from '../components/SampleScanResultPanel';
import ExtraSampleNoDataModal from '../components/ExtraSampleNoDataModal';
import { api } from '../services/api';
import { canEnterResults, canVerifyReports } from '../utils/roles';
import { useAuth } from '../context/AuthContext';
import { sanitizeBarcodeScannedValue } from '../utils/barcodeScan';

export default function SampleScan() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [barcode, setBarcode] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [noDataBarcode, setNoDataBarcode] = useState(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const openMachineEntry = useCallback((registrationId) => {
    if (!registrationId) return;
    navigate(`/clinical/result-entry?registrationId=${registrationId}`);
  }, [navigate]);

  const openReportPreview = useCallback((registrationId) => {
    if (!registrationId) return;
    navigate(`/clinical/report-preview?id=${registrationId}`);
  }, [navigate]);

  const runScan = useCallback(async (rawValue) => {
    const cleaned = sanitizeBarcodeScannedValue(rawValue ?? barcode);
    if (!cleaned) {
      setError('Scan or enter the barcode from the blood tube.');
      setResult(null);
      return;
    }

    setBarcode(cleaned);
    setLoading(true);
    setError('');
    setResult(null);

    try {
      const data = await api.scanSampleBarcode(cleaned);
      setResult(data);
      if (!data.found) {
        setNoDataBarcode(cleaned);
        setError('');
      }
    } catch (err) {
      setError(err.message || 'Scan failed. Try again.');
    } finally {
      setLoading(false);
      inputRef.current?.focus();
      inputRef.current?.select();
    }
  }, [barcode]);

  const handleScannerInput = (event) => {
    if (event.key !== 'Enter' && event.key !== 'Tab') return;
    event.preventDefault();
    runScan(event.currentTarget.value);
  };

  return (
    <Layout activePage="sample-scan">
      <main className="dash-main sample-scan-page">
        <section className="sample-scan-panel">
          <h1 className="sample-scan-title">Scan Sample Tube</h1>

          <div className="sample-scan-input-row">
            <input
              ref={inputRef}
              type="text"
              className="field-highlight-barcode sample-scan-input"
              value={barcode}
              placeholder="Click here and scan tube barcode…"
              onChange={(e) => {
                setBarcode(sanitizeBarcodeScannedValue(e.target.value));
                setError('');
              }}
              onKeyDown={handleScannerInput}
              autoComplete="off"
              spellCheck={false}
              aria-label="Sample tube barcode scanner input"
            />
            <QrScanButton
              label="Scan QR"
              title="Scan tube barcode with phone camera"
              onScan={(value) => runScan(value)}
            />
            <button
              type="button"
              className="sample-scan-submit"
              onClick={() => runScan(barcode)}
              disabled={loading}
            >
              {loading ? 'Loading…' : 'Look up'}
            </button>
          </div>

          {error && <p className="sample-scan-message sample-scan-message--error">{error}</p>}

          <SampleScanResultPanel
            result={result}
            classPrefix="sample-scan"
            showActions
            actions={(
              <div className="sample-scan-actions">
                {canEnterResults(user) && (
                  <button
                    type="button"
                    className="sample-scan-action-btn"
                    onClick={() => openMachineEntry(result?.registration_id)}
                  >
                    Enter Machine Readings
                  </button>
                )}
                {canVerifyReports(user) && (
                  <button
                    type="button"
                    className="sample-scan-action-btn sample-scan-action-btn--secondary"
                    onClick={() => openReportPreview(result?.registration_id)}
                  >
                    Cross-verify / Approve
                  </button>
                )}
                <button
                  type="button"
                  className="sample-scan-action-btn sample-scan-action-btn--secondary"
                  onClick={() => openReportPreview(result?.registration_id)}
                >
                  View Report
                </button>
              </div>
            )}
          />
        </section>
      </main>
      <Footer />
      <ExtraSampleNoDataModal barcode={noDataBarcode} onClose={() => setNoDataBarcode(null)} />
    </Layout>
  );
}
