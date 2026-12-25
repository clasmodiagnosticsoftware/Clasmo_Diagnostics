import { applyCalculatedParameterValues, isCalculatedParameter } from './calculatedParameters';
import { calculateResultFlag, buildReportContext } from './resultFlags';

/**
 * Merge stored report values with calculated parameters.
 * Print and preview keep a saved calculated result so the formula is not run again.
 * Entry screens pass preserveCalculated: false so the live formula stays on screen.
 */
export function mergeReportValues(report, { preserveCalculated = true } = {}) {
  const parameters = report?.parameters || [];
  const stored = {};
  (report?.values || []).forEach((v) => {
    stored[v.parameter] = v.value;
  });
  parameters.forEach((p) => {
    if (stored[p.id] === undefined) stored[p.id] = '';
  });
  if (!parameters.length) return stored;
  const inputs = { ...stored };
  if (!preserveCalculated) {
    parameters.forEach((p) => {
      if (isCalculatedParameter(p)) inputs[p.id] = '';
    });
  }
  const calculated = applyCalculatedParameterValues(parameters, inputs);
  if (!preserveCalculated) return calculated;
  parameters.forEach((p) => {
    if (!isCalculatedParameter(p)) return;
    const saved = stored[p.id];
    if (String(saved ?? '').trim() !== '') calculated[p.id] = saved;
  });
  return calculated;
}

export function rowHasResult(row) {
  return String(row?.result ?? row?.value ?? '').trim() !== '';
}

function keepRowsWithResults(groups) {
  const next = {};
  Object.entries(groups).forEach(([key, rows]) => {
    const filled = (rows || []).filter(rowHasResult);
    if (filled.length) next[key] = filled;
  });
  return next;
}

function legacyValueGroups(values) {
  const groups = {};
  (values || []).forEach((v) => {
    const key = v.test_name || 'General';
    if (!groups[key]) groups[key] = [];
    groups[key].push(v);
  });
  return keepRowsWithResults(groups);
}

/**
 * Build report sheet rows grouped by test — includes calculated results for preview / print / download.
 */
export function groupReportParameters(report) {
  const parameters = report?.parameters || [];
  if (!parameters.length) {
    return legacyValueGroups(report?.values);
  }

  const merged = mergeReportValues(report);
  const details = report?.patient_details || {};
  const patient = buildReportContext({
    patient_age: report?.patient_age ?? details.age_years,
    age_years: report?.patient_age ?? details.age_years,
    age_months: details.age_months ?? report?.age_months,
    age_days: details.age_days ?? report?.age_days,
    age_display: details.age_display,
    gender: report?.patient_gender ?? details.gender,
    patient_gender: report?.patient_gender ?? details.gender,
    patient_details: details,
  });

  const groups = {};
  parameters.forEach((p) => {
    const key = p.test_name || 'General';
    if (!groups[key]) groups[key] = [];
    const existing = (report.values || []).find((v) => v.parameter === p.id);
    const result = merged[p.id] ?? existing?.value ?? '';
    const row = {
      id: p.id,
      parameter_id: p.id,
      parameter_name: p.parameter_name,
      sort_order: p.sort_order ?? 0,
      result,
      unit: p.unit || existing?.unit || '',
      reference_range: existing?.reference_range,
      reference_range_male: p.reference_range_male,
      reference_range_female: p.reference_range_female,
      reference_range_child: p.reference_range_child,
      reference_range_adult: p.reference_range_adult,
      reference_range_newborn: p.reference_range_newborn,
      reference_range_visible: p.reference_range_visible,
      reference_range_display: p.reference_range_display,
      critical_low: p.critical_low ?? existing?.critical_low,
      critical_high: p.critical_high ?? existing?.critical_high,
      method: p.method || existing?.method || '',
      flag: existing?.flag || calculateResultFlag(result, {
        ...p,
        reference_range: existing?.reference_range,
      }, patient),
      source: existing?.source || (isCalculatedParameter(p) ? 'calculated' : ''),
      calculated: isCalculatedParameter(p),
    };
    groups[key].push(row);
  });

  Object.values(groups).forEach((rows) => {
    rows.sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));
  });
  return keepRowsWithResults(groups);
}

export function buildSubmitValuesPayload(parameters, values) {
  const merged = applyCalculatedParameterValues(parameters || [], values || {});
  return Object.entries(merged)
    .filter(([, v]) => String(v).trim() !== '')
    .map(([parameter_id, value]) => ({
      parameter_id: Number(parameter_id),
      value: String(value),
    }));
}