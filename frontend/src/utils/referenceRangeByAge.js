/**
 * Age-banded reference ranges (e.g. Ammonia: newborn / child / adult in reference_range_display).
 */

function parseAgeYearsFromText(value) {
  if (value == null || value === '') return null;
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  const text = String(value);
  const yearsMatch = text.match(/(\d+)\s*(?:Y|Yr|Years?)\b/i)
    || text.match(/-(\d+)\s*\(Y\)/i)
    || text.match(/\b(\d+)\s*\(Y\)/i);
  if (yearsMatch) return Number(yearsMatch[1]);
  const bare = Number(text);
  return Number.isFinite(bare) ? bare : null;
}

/** @returns {'newborn' | 'child' | 'adult' | null} */
export function resolvePatientAgeBand(source = {}) {
  const details = source.patient_details && typeof source.patient_details === 'object'
    ? { ...source.patient_details, ...source }
    : source;

  const yearsRaw = details.age_years ?? details.patient_age ?? source.patient_age;
  let years = parseAgeYearsFromText(yearsRaw);
  if (years == null) {
    years = parseAgeYearsFromText(details.age_display ?? details.age_gender);
  }
  const months = Number(details.age_months) || 0;
  const days = Number(details.age_days) || 0;

  if (years == null) return null;
  if (years >= 18) return 'adult';
  if (years >= 1) return 'child';
  return 'newborn';
}

const RANGE_TOKEN_RE = /([\d.]+\s*-\s*[\d.]+|<\s*[\d.]+|>\s*[\d.]+)/i;

function classifyAgeBandLine(line) {
  const lower = line.toLowerCase();
  if (/new\s*-?\s*born|neonat|neonate|infant|\bbaby\b|\bbabies\b/.test(lower)) return 'newborn';
  if (/\bchildren\b|\bchild\b|\bpediatric\b|\bpaediatric\b/.test(lower)) return 'child';
  if (/\badults?\b/.test(lower)) return 'adult';
  return '';
}

function rangeText(parameter, name) {
  return String(parameter?.[name] || '').trim();
}

/** @returns {{ newborn: string, child: string, adult: string }} */
export function parseAgeBandedRanges(displayText = '') {
  const bands = { newborn: '', child: '', adult: '' };
  const body = String(displayText || '').trim();
  if (!body) return bands;

  const lines = body.includes('\n') ? body.split('\n') : [body];
  lines.forEach((raw) => {
    const line = raw.trim();
    if (!line) return;
    const band = classifyAgeBandLine(line);
    if (!band) return;
    const rangeMatch = line.match(RANGE_TOKEN_RE);
    if (!rangeMatch) return;
    const token = rangeMatch[1].replace(/\s+/g, ' ').trim();
    if (!bands[band]) bands[band] = token;
  });
  return bands;
}

export function hasAgeBandedDisplay(displayText = '') {
  const bands = parseAgeBandedRanges(displayText);
  return Boolean(bands.newborn || bands.child || bands.adult);
}

/** Pick numeric range string for an age band from parameter fields + display text. */
export function selectBandedReferenceRange(parameter = {}, ageBand) {
  if (!ageBand) return '';
  const display = rangeText(parameter, 'reference_range_display');
  const banded = parseAgeBandedRanges(display);
  if (ageBand === 'newborn') {
    return rangeText(parameter, 'reference_range_newborn') || banded.newborn || '';
  }
  if (ageBand === 'child') {
    return rangeText(parameter, 'reference_range_child') || banded.child || '';
  }
  if (ageBand === 'adult') {
    return rangeText(parameter, 'reference_range_adult')
      || banded.adult
      || rangeText(parameter, 'reference_range_male')
      || rangeText(parameter, 'reference_range_female')
      || '';
  }
  return '';
}

export function formatAllReferenceRanges(parameter = {}) {
  const lines = [];
  const add = (label, value) => {
    const text = String(value || '').trim();
    if (text) lines.push(`${label}: ${text}`);
  };
  add('Baby', parameter.reference_range_newborn);
  add('Children', parameter.reference_range_child);
  add('Male', parameter.reference_range_male);
  add('Female', parameter.reference_range_female);
  add('Adult', parameter.reference_range_adult);
  return lines.join('\n');
}

export function rangesFromParameter(parameter = {}) {
  const display = rangeText(parameter, 'reference_range_display');
  const banded = parseAgeBandedRanges(display);
  const male = rangeText(parameter, 'reference_range_male');
  const female = rangeText(parameter, 'reference_range_female');
  const child = rangeText(parameter, 'reference_range_child') || banded.child;
  const newborn = rangeText(parameter, 'reference_range_newborn') || banded.newborn;
  let adult = rangeText(parameter, 'reference_range_adult') || banded.adult;
  if (!adult) {
    if (male && (!female || female === male)) adult = male;
    else if (!male && !female && display && !hasAgeBandedDisplay(display) && !display.includes('\n')) {
      adult = display;
    }
  }
  return {
    reference_range_newborn: newborn,
    reference_range_child: child,
    reference_range_male: male,
    reference_range_female: female,
    reference_range_adult: adult,
  };
}