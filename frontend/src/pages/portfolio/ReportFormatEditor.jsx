import { useEffect, useState } from 'react';
import { api } from '../../services/api';
import { emptyRangeVisibility, rangesFromParameter } from '../../utils/referenceRangeByAge';

const RANGE_FIELDS = [
  ['reference_range_newborn', 'newborn', 'Baby'],
  ['reference_range_child', 'child', 'Children'],
  ['reference_range_male', 'male', 'Male'],
  ['reference_range_female', 'female', 'Female'],
  ['reference_range_adult', 'adult', 'Adult'],
];

function emptyRow() {
  return {
    key: `new-${Date.now()}-${Math.random().toString(16).slice(2)}`,
    id: null,
    parameter_name: '',
    unit: '',
    method: '',
    formula: '',
    reference_range_newborn: '',
    reference_range_child: '',
    reference_range_male: '',
    reference_range_female: '',
    reference_range_adult: '',
    reference_range_visible: emptyRangeVisibility(),
    sample_value: '',
  };
}

function rowsFromParameters(parameters) {
  const list = (parameters || []).map((param) => ({
    key: `p-${param.id}`,
    id: param.id,
    parameter_name: param.parameter_name || '',
    unit: param.unit || '',
    method: param.method || '',
    formula: param.formula || '',
    ...rangesFromParameter(param),
    sample_value: param.sample_value || '',
  }));
  return list.length ? list : [emptyRow()];
}

function interpretationOf(test) {
  const extras = test?.report_extra_sections || {};
  return extras.INTERPRETATION || extras.Interpretation || extras.interpretation || '';
}

export default function ReportFormatEditor({
  mode,
  tests,
  selectedTest,
  onCancel,
  onSaved,
  onRemoved,
}) {
  const [testId, setTestId] = useState(selectedTest?.id ? String(selectedTest.id) : '');
  const [testName, setTestName] = useState(mode === 'edit' ? (selectedTest?.name || '') : '');
  const [sampleType, setSampleType] = useState(mode === 'edit' ? (selectedTest?.sample_type || '') : 'SERUM');
  const [rows, setRows] = useState(() => (mode === 'edit' ? [emptyRow()] : [emptyRow()]));
  const [clinical, setClinical] = useState(mode === 'edit' ? (selectedTest?.clinical_significance || '') : '');
  const [interpretation, setInterpretation] = useState(mode === 'edit' ? interpretationOf(selectedTest) : '');
  const [note, setNote] = useState(mode === 'edit' ? (selectedTest?.report_note || '') : '');
  const [comments, setComments] = useState(mode === 'edit' ? (selectedTest?.report_comments || '~~End of report~~') : '~~End of report~~');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (mode !== 'edit' || !testId) return undefined;
    const test = tests.find((item) => String(item.id) === String(testId));
    if (test) {
      setTestName(test.name || '');
      setSampleType(test.sample_type || '');
      setClinical(test.clinical_significance || '');
      setInterpretation(interpretationOf(test));
      setNote(test.report_note || '');
      setComments(test.report_comments || '~~End of report~~');
    }
    let cancelled = false;
    setLoading(true);
    setError('');
    api.getTestParameters({ test_id: testId, active_only: 'true' })
      .then((list) => {
        if (cancelled) return;
        const sorted = (Array.isArray(list) ? list : []).slice().sort(
          (a, b) => (a.sort_order || 0) - (b.sort_order || 0),
        );
        setRows(rowsFromParameters(sorted));
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Could not load this format.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [mode, testId, tests]);

  function updateRow(key, field, value) {
    setRows((prev) => prev.map((row) => (row.key === key ? { ...row, [field]: value } : row)));
  }

  function moveRow(key, direction) {
    setRows((prev) => {
      const index = prev.findIndex((row) => row.key === key);
      if (index < 0) return prev;
      const target = direction === 'up' ? index - 1 : index + 1;
      if (target < 0 || target >= prev.length) return prev;
      const next = [...prev];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  }

  async function handleRemoveTest() {
    if (mode !== 'edit' || !testId) return;
    const label = testName.trim() || 'this test';
    if (!window.confirm(`Remove "${label}" from the catalog? This cannot be undone.`)) return;
    setRemoving(true);
    setError('');
    try {
      await api.deleteReportFormat(testId);
      onRemoved?.(Number(testId));
    } catch (err) {
      setError(err.message || 'Could not remove this test.');
    } finally {
      setRemoving(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setError('');
    const payload = {
      test_name: testName.trim(),
      sample_type: sampleType.trim(),
      clinical_significance: clinical,
      interpretation,
      report_note: note,
      report_comments: comments,
      parameters: rows
        .filter((row) => row.parameter_name.trim())
        .map((row) => ({
          id: row.id,
          parameter_name: row.parameter_name.trim(),
          unit: row.unit,
          method: row.method,
          formula: row.formula,
          reference_range_newborn: row.reference_range_newborn,
          reference_range_child: row.reference_range_child,
          reference_range_male: row.reference_range_male,
          reference_range_female: row.reference_range_female,
          reference_range_adult: row.reference_range_adult,
          reference_range_visible: row.reference_range_visible,
          sample_value: row.sample_value,
        })),
    };
    try {
      const saved = await api.saveReportFormat(payload, mode === 'edit' ? testId : null);
      onSaved(saved);
    } catch (err) {
      setError(err.message || 'Could not save this report format.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="report-format-editor no-print" onSubmit={handleSubmit}>
      <div className="report-format-editor-head">
        <h3>{mode === 'create' ? 'Create report format' : 'Edit report format'}</h3>
        <button type="button" className="btn-outline" onClick={onCancel}>Close</button>
      </div>
      {error && <p className="login-error">{error}</p>}
      {mode === 'edit' && (
        <label className="report-format-field">
          <span>Existing test</span>
          <select value={testId} onChange={(e) => setTestId(e.target.value)} required>
            <option value="">Select a test</option>
            {tests.map((test) => (
              <option key={test.id} value={test.id}>{test.name}</option>
            ))}
          </select>
        </label>
      )}
      <div className="report-format-grid">
        <label className="report-format-field">
          <span>Test name</span>
          <input value={testName} onChange={(e) => setTestName(e.target.value)} required />
        </label>
        <label className="report-format-field">
          <span>Sample type</span>
          <input value={sampleType} onChange={(e) => setSampleType(e.target.value)} placeholder="SERUM" />
        </label>
      </div>
      <div className="report-format-rows">
        <div className="report-format-rows-head">
          <span className="report-format-order-col">Order</span>
          <span>Description</span>
          <span>Unit</span>
          <span>Method</span>
          <span>Formula</span>
          <span>Sample result</span>
          <span />
        </div>
        {rows.map((row, rowIndex) => (
          <div className="report-format-rows-line" key={row.key}>
            <div className="report-format-row-order">
              <button
                type="button"
                className="report-format-order-btn"
                aria-label={`Move ${row.parameter_name || 'row'} up`}
                disabled={rowIndex === 0}
                onClick={() => moveRow(row.key, 'up')}
              >
                ↑
              </button>
              <button
                type="button"
                className="report-format-order-btn"
                aria-label={`Move ${row.parameter_name || 'row'} down`}
                disabled={rowIndex === rows.length - 1}
                onClick={() => moveRow(row.key, 'down')}
              >
                ↓
              </button>
            </div>
            <input
              value={row.parameter_name}
              onChange={(e) => updateRow(row.key, 'parameter_name', e.target.value)}
              placeholder="Test description"
              required={rows.length === 1}
            />
            <input
              value={row.unit}
              onChange={(e) => updateRow(row.key, 'unit', e.target.value)}
              placeholder="Unit"
            />
            <input
              value={row.method}
              onChange={(e) => updateRow(row.key, 'method', e.target.value)}
              placeholder="Method"
            />
            <input
              value={row.formula}
              onChange={(e) => updateRow(row.key, 'formula', e.target.value)}
              placeholder="(Urea) / 2.14"
            />
            <input
              value={row.sample_value}
              onChange={(e) => updateRow(row.key, 'sample_value', e.target.value)}
              placeholder="Optional"
            />
            <button
              type="button"
              className="btn-outline"
              onClick={() => setRows((prev) => (prev.length === 1 ? [emptyRow()] : prev.filter((item) => item.key !== row.key)))}
            >
              Remove
            </button>
            <div className="report-format-range-grid">
              {RANGE_FIELDS.map(([field, visibleKey, label]) => (
                <label key={field} className="report-format-range-field">
                  <span className="report-format-range-tick">
                    <input
                      type="checkbox"
                      checked={Boolean(row.reference_range_visible?.[visibleKey])}
                      onChange={(e) => updateRow(row.key, 'reference_range_visible', {
                        ...(row.reference_range_visible || emptyRangeVisibility()),
                        [visibleKey]: e.target.checked,
                      })}
                    />
                    Show {label}
                  </span>
                  <input
                    value={row[field]}
                    onChange={(e) => {
                      const value = e.target.value;
                      updateRow(row.key, field, value);
                      if (value.trim()) {
                        updateRow(row.key, 'reference_range_visible', {
                          ...(row.reference_range_visible || emptyRangeVisibility()),
                          [visibleKey]: true,
                        });
                      }
                    }}
                    placeholder={`${label} range`}
                  />
                </label>
              ))}
            </div>
          </div>
        ))}
        <button type="button" className="btn-outline" onClick={() => setRows((prev) => [...prev, emptyRow()])}>
          Add row
        </button>
      </div>
      <label className="report-format-field">
        <span>Clinical significance</span>
        <textarea rows={4} value={clinical} onChange={(e) => setClinical(e.target.value)} />
      </label>
      <label className="report-format-field">
        <span>Interpretation</span>
        <textarea rows={4} value={interpretation} onChange={(e) => setInterpretation(e.target.value)} />
      </label>
      <label className="report-format-field">
        <span>Note</span>
        <textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      <label className="report-format-field">
        <span>Comments</span>
        <textarea rows={2} value={comments} onChange={(e) => setComments(e.target.value)} />
      </label>
      <div className="report-format-editor-actions">
        {mode === 'edit' && testId && (
          <button
            type="button"
            className="btn-outline report-format-remove-test"
            disabled={saving || loading || removing}
            onClick={handleRemoveTest}
          >
            {removing ? 'Removing…' : 'Remove test'}
          </button>
        )}
        <button type="submit" className="btn-blue" disabled={saving || loading || removing}>
          {saving ? 'Saving…' : 'Save and show letterhead'}
        </button>
      </div>
      {loading && <p>Loading current format…</p>}
    </form>
  );
}
