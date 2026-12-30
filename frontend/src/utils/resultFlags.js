import {
  hasAgeBandedDisplay,
  normalizeRangeVisibility,
  parseAgeBandedRanges,
  resolvePatientAgeBand,
  selectBandedReferenceRange,
} from './referenceRangeByAge';
import { isPositiveNegativeResult } from './qualitativeResults';

function parseNumeric(value) {
  if (value == null || value === '') return null;
  const match = String(value).replace(/,/g, '').match(/-?\d+\.?\d*/);
  if (!match) return null;
  const num = Number(match[0]);
  return Number.isNaN(num) ? null : num;
}

function parseRange(rangeStr) {
  if (!rangeStr || !String(rangeStr).trim()) return [null, null];
  const text = String(rangeStr).trim().replace('–', '-');
  if (text.startsWith('<')) return [null, parseNumeric(text.slice(1))];
  if (text.startsWith('>')) return [parseNumeric(text.slice(1)), null];
  if (text.includes('-')) {
    const [lowPart, highPart] = text.split('-', 2);
    return [parseNumeric(lowPart), parseNumeric(highPart)];
  }
  const single = parseNumeric(text);
  return single == null ? [null, null] : [single, single];
}

function visibleRange(parameter, key, field) {
  const visibility = normalizeRangeVisibility(parameter.reference_range_visible);
  const text = (parameter[field] || '').trim();
  if (!visibility || visibility[key]) return text;
  return '';
}

export function selectReferenceRange(parameter, report) {
  if (isPositiveNegativeResult(parameter)) return '';
  const details = report?.patient_details || report || {};
  const ageBand = resolvePatientAgeBand(report?.patient_details ? report : details);
  const gender = (report?.patient_gender ?? details.gender ?? details.patient_gender ?? '').toLowerCase();
  const visibility = normalizeRangeVisibility(parameter.reference_range_visible);
  const display = visibility ? '' : (parameter.reference_range_display || '').trim();
  const newborn = visibleRange(parameter, 'newborn', 'reference_range_newborn');
  const child = visibleRange(parameter, 'child', 'reference_range_child');
  const adult = visibleRange(parameter, 'adult', 'reference_range_adult');
  const male = visibleRange(parameter, 'male', 'reference_range_male');
  const female = visibleRange(parameter, 'female', 'reference_range_female');
  const bands = parseAgeBandedRanges(display);

  if (ageBand === 'newborn') {
    const selected = newborn || bands.newborn || child || adult || male || female;
    if (selected) return selected;
  } else if (ageBand === 'child') {
    const selected = child || bands.child || adult || male || female || newborn;
    if (selected) return selected;
  } else if (ageBand === 'adult') {
    let selected = '';
    if (gender === 'female') selected = female || adult || male;
    else if (gender === 'male') selected = male || adult || female;
    else selected = adult || male || female;
    if (selected) return selected;
  }

  const age = report?.patient_age ?? details.age_years ?? 0;
  if (age >= 1 && age <= 12 && child) {
    return child;
  }
  if (gender === 'female' && female) {
    return female;
  }

  const legacy = male
    || female
    || adult
    || child
    || newborn
    || parameter.reference_range
    || '';

  if (legacy) return legacy;

  if (display && hasAgeBandedDisplay(display)) {
    return bands.adult || bands.child || bands.newborn || '';
  }

  return display;
}

export function calculateResultFlag(value, parameter, report) {
  const numeric = parseNumeric(value);
  if (numeric == null) return 'Normal';

  if (parameter.critical_low != null && numeric <= Number(parameter.critical_low)) return 'Critical';
  if (parameter.critical_high != null && numeric >= Number(parameter.critical_high)) return 'Critical';

  const [low, high] = parseRange(selectReferenceRange(parameter, report));
  if (low != null && numeric < low) return 'Low';
  if (high != null && numeric > high) return 'High';
  return 'Normal';
}

export function isAbnormalFlag(flag) {
  return flag === 'High' || flag === 'Low' || flag === 'Critical';
}

export function buildReportContext(demographics = {}) {
  return {
    patient_age: demographics.patient_age ?? demographics.age_years ?? null,
    patient_gender: demographics.gender || demographics.patient_gender || '',
    age_months: demographics.age_months ?? null,
    age_days: demographics.age_days ?? null,
    patient_details: demographics,
  };
}

export function resolveResultFlag(row, value, reportContext) {
  const parameter = {
    reference_range: row.reference_range,
    reference_range_male: row.reference_range_male,
    reference_range_female: row.reference_range_female,
    reference_range_child: row.reference_range_child,
    reference_range_adult: row.reference_range_adult,
    reference_range_newborn: row.reference_range_newborn,
    reference_range_visible: row.reference_range_visible,
    reference_range_display: row.reference_range_display,
    critical_low: row.critical_low,
    critical_high: row.critical_high,
  };
  const computed = calculateResultFlag(value, parameter, reportContext);
  if (parseNumeric(value) != null) return computed;
  return row.flag || computed;
}

export function groupParameters(parameters = []) {
  const groups = {};
  parameters.forEach((param) => {
    const key = param.test_name || `Test ${param.test}`;
    if (!groups[key]) groups[key] = [];
    groups[key].push(param);
  });
  return groups;
}

// Re-export for report sheet / clinical UI
export {
  hasAgeBandedDisplay,
  parseAgeBandedRanges,
  resolvePatientAgeBand,
  selectBandedReferenceRange,
} from './referenceRangeByAge';